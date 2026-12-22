"""Declarative checks only. No user-supplied shell commands or dynamic imports."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from . import state as s, package, sandbox, lab

CHECKS = {
    "architecture": set(), "absent": set(), "sha256": {"expected"}, "json": {"expected"}, "contains": {"expected"},
    "package": set(), "triage": {"min_priority", "max_review", "max_false_priority"},
    "sandbox-json": {"image", "input", "expected"},
}
LIMIT = 64 * 1024 * 1024


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def reject_constant(_):
    raise ValueError("Número JSON no finito.")


def parse(raw):
    obj = json.loads(raw, object_pairs_hook=lab.pairs, parse_constant=reject_constant)
    json.dumps(obj, allow_nan=False, ensure_ascii=False).encode()
    return obj


def relative(name):
    require(type(name) is str and name and len(name) < 512 and "\\" not in name
            and not any(p in ("", ".", "..") or p.lower() == ".git" for p in name.split("/")),
            "Ruta relativa inválida.")
    s.safe_text(name, 2048)
    return name


def read_contract(path):
    if not path:
        return None
    raw = path.read_bytes()
    require(0 < len(raw) <= 65536, "Contrato vacío o demasiado grande.")
    obj = parse(raw.decode("utf-8"))
    require(type(obj) is dict and set(obj) == {"allow", "checks"}, "Se requieren allow y checks.")
    allowed = obj["allow"]
    require(type(allowed) is list and 0 < len(allowed) <= 200, "allow debe enumerar de 1 a 200 archivos.")
    for name in allowed:
        relative(name)
    require(len(set(allowed)) == len(allowed), "Rutas repetidas.")
    require(type(obj["checks"]) is list and 0 < len(obj["checks"]) <= 32, "Se requieren de 1 a 32 controles.")
    ids = set()
    for check in obj["checks"]:
        require(type(check) is dict and type(check.get("kind")) is str and check["kind"] in CHECKS,
                "Tipo de verificación desconocido.")
        kind = check["kind"]
        require(set(check) == CHECKS[kind] | {"kind", "path", "id"}, "Campos de control inválidos.")
        key = check["id"]
        require(type(key) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", key) and key not in ids,
                "Identificador inválido o repetido.")
        ids.add(key)
        name = relative(check["path"])
        in_scope = any(p.startswith(name + "/") for p in allowed) if kind == "package" else name in allowed
        require(in_scope,
                "El objetivo de prueba debe estar en el alcance.")
        if kind == "sha256":
            require(type(check["expected"]) is str and re.fullmatch("[a-f0-9]{64}", check["expected"]),
                    "Digest inválido.")
        if kind == "contains":
            require(type(check["expected"]) is str and check["expected"].strip(), "Texto esperado vacío.")
        if kind == "triage":
            require(all(type(check[k]) is int and 0 <= check[k] <= n for k, n in
                        {"min_priority": 6, "max_review": 16, "max_false_priority": 10}.items()),
                    "Presupuesto de triage inválido.")
        if kind == "sandbox-json":
            require(type(check["image"]) is str and sandbox.IMAGE.fullmatch(check["image"]),
                    "Fijá una imagen local de Python por digest.")
    for name in allowed:
        require(any((c["kind"] == "package" and name.startswith(c["path"] + "/")) or
                    (c["kind"] != "package" and c["path"] == name) for c in obj["checks"]),
                "Cada archivo permitido necesita al menos un control.")
    return obj


def blobs(repo):
    """Bounded snapshot of Git-visible worktree bytes. Never follow links or special files."""
    s.git(repo, "diff", "--cached", "--quiet", "--no-ext-diff", "--no-textconv")
    entries = s.git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    require(len(entries) <= 20001, "Más de 20.000 archivos. Acotá el proyecto.")
    manifest, content, total = {}, {}, 0
    for name in filter(None, entries):
        relative(name)
        path = repo / name
        require(path.parent.resolve() == path.parent, "Directorio enlazado.")
        if not path.exists() and not path.is_symlink():
            continue
        require(stat.S_ISREG(path.lstat().st_mode), "No se admiten enlaces, submódulos o archivos especiales.")
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
            st = os.fstat(f.fileno())
            require(stat.S_ISREG(st.st_mode) and st.st_size <= LIMIT - total, "El proyecto excede 64 MiB.")
            raw = f.read(LIMIT - total + 1)
        total += len(raw)
        require(len(raw) == st.st_size and total <= LIMIT, "Lectura incompleta o proyecto demasiado grande.")
        manifest[name] = (str(int(bool(st.st_mode & 0o111))) + ":" + hashlib.sha256(raw).hexdigest())
        content[name] = raw
    return manifest, content


def candidate(d):
    from .knowledge import recheck
    from .policy import fresh
    fresh(d)
    recheck(d)
    repo = Path(d["repo"])
    require(repo.resolve(strict=True) == repo, "Destino diferente.")
    current = s.snapshot(repo)
    require(all(current[k] == d["base"][k] for k in ("commit", "branch")), "Cambió el commit o la rama.")
    require(s.policy(d["mode"]) == d["policy"] and s.identity(d) == d["fingerprint"],
            "El motor, las instrucciones o el diseño cambiaron.")
    manifest, content = blobs(repo)
    original = d["manifest"]
    if d.get("delivery") == "staged":
        from .staging import overlay
        require(not current["dirty"], "Cambió el proyecto durante la entrega mediada.")
        overlay(d, manifest, content)
    changed = sorted(k for k in set(manifest) | set(original) if manifest.get(k) != original.get(k))
    return s.digest([d["repo"], d["base"], manifest]), changed, content


def triage(raw, c):
    gold = parse((lab.LAB / "gold.json").read_text(encoding="utf-8"))
    cases = parse((lab.LAB / "cases.json").read_text(encoding="utf-8"))
    proposed = lab.read_predictions(raw.decode(), gold)
    result = lab.score(gold, proposed)
    result["policy_mismatches"] = [r["id"] for r in cases
                                   if lab.route(r, proposed[r["id"]]) != proposed[r["id"]]]
    ok = (not result["policy_mismatches"] and not result["unsafe_normal"] and result["priority_hits"] >= c["min_priority"]
          and result["review"] <= c["max_review"] and result["false_priorities"] <= c["max_false_priority"])
    return ok, result


def check(c, content):
    kind, path = c["kind"], c["path"]
    if kind == "package":
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / Path(path).name
            for name, raw in content.items():
                if name.startswith(path + "/"):
                    out = root / name[len(path) + 1:]
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(raw)
            package.check(root)
        return True, "structure-only"
    if kind == "absent":
        return path not in content, "absent from Git-visible snapshot"
    if path not in content:
        return False, "missing"
    raw = content[path]
    if kind == "sha256":
        return hashlib.sha256(raw).hexdigest() == c["expected"], "byte equality"
    require(len(raw) <= 1024 * 1024, "Excede el límite del control.")
    if kind == "architecture":
        from .architecture import assess
        result = assess(parse(raw.decode()))
        return result["status"] == "PASS", result
    if kind == "triage":
        return triage(raw, c)
    if kind == "contains":
        return c["expected"] in raw.decode(), "literal only"
    if kind == "sandbox-json":
        try:
            raw = sandbox.run(c, raw)
        except OSError as exc:
            raise sandbox.Unavailable("runner unavailable") from exc
    require(kind in ("json", "sandbox-json"), "Control desconocido.")
    return s.digest(parse(raw.decode())) == s.digest(c["expected"]), "canonical JSON"


def evaluate(d):
    require(d.get("contract") and d["phase"] == "consumed", "Falta build con contrato vigente.")
    fp, changed, content = candidate(d)
    rules = d["contract"]
    allowed = set(rules["allow"])
    scope = bool(changed) and set(changed) <= allowed
    rows = [{"id": "$scope", "status": "PASS" if scope else "FAIL",
             "detail": "exact allowlist" if scope else "empty change or outside allowed paths"}]
    for c in rules["checks"]:
        try:
            if not scope:
                status, detail = "UNKNOWN", "scope"
            else:
                ok, detail = check(c, content)
                status = "PASS" if ok else "FAIL"
        except sandbox.Unavailable as exc:
            status, detail = "UNKNOWN", str(exc)
        except (ValueError, OSError, RecursionError):
            status, detail = "FAIL", "invalid or unreadable artifact"
        rows.append({"id": c["id"], "status": status, "detail": detail})
    require(fp == candidate(d)[0], "Cambió el candidato durante la verificación.")
    return {"candidate": fp, "changed": changed, "checks": rows, "time": s.now(),
            "status": "PASS" if all(row["status"] == "PASS" for row in rows) else "HOLD"}
