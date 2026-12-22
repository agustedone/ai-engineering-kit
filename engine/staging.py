"""An inert text overlay in private task state. Never materialize supplied paths in the checkout."""
import hashlib
import json
from pathlib import Path
import sys
import time
import unicodedata

from . import state as s, contracts, lab
from .contracts import require

MAX_BYTES = 1024 * 1024


def canonical(name):
    contracts.relative(name)
    key = unicodedata.normalize("NFD", name).casefold()
    require(all(part == part.strip() and not part.endswith(".") and ":" not in part
                and "\n" not in part and "\t" not in part for part in key.split("/")),
            "Ruta ambigua.")
    return key


def validate_paths(allowed, manifest):
    known = {}
    leaves = set()
    for path in list(manifest) + list(allowed):
        pieces = path.split("/")
        for i in range(1, len(pieces)+1):
            prefix = "/".join(pieces[:i])
            key = canonical(prefix)
            require(known.setdefault(key, prefix) == prefix, "Alias de ruta ambiguo.")
        leaves.add(key)
    require(all(parent.as_posix() not in leaves for name in leaves for parent in Path(name).parents),
            "Un archivo no puede ser directorio.")


def check_destinations(d, paths):
    """Check proposed destinations against actual directory entries, including ignored files."""
    directories = {}
    for name in paths:
        parent = Path(d["repo"])
        for part in name.split("/"):
            if parent not in directories:
                entries = {}
                for child in parent.iterdir():
                    key = unicodedata.normalize("NFD", child.name).casefold()
                    entries.setdefault(key, []).append(child.name)
                directories[parent] = entries
            matches = directories[parent].get(canonical(part), [])
            if not matches:
                break
            require(matches == [part], "Existe un alias local de la ruta propuesta.")
            child = parent / part
            require(not child.is_symlink(), "Destino enlazado.")
            if child.relative_to(d["repo"]).as_posix() == name:
                require(name in d["manifest"] and child.is_file(), "Colisión con un destino local oculto.")
            else:
                require(child.is_dir(), "Un componente de la ruta no es un directorio.")
            parent = child


def effective(contract, raw):
    """Preserve raw input separately. Checks, review and export all use the transformed data."""
    output = raw.copy()
    changes = {}
    for path in sorted({c["path"] for c in contract["checks"] if c["kind"] == "triage"}):
        if path not in raw:
            continue
        cases = contracts.parse((lab.LAB / "cases.json").read_text(encoding="utf-8"))
        proposed = lab.read_predictions(raw[path], {c["id"] for c in cases})
        routes = {c["id"]: lab.route(c, proposed[c["id"]]) for c in cases}
        changes[path] = {k: [proposed[k], v] for k, v in routes.items() if proposed[k] != v}
        output[path] = "".join(json.dumps({"id": k, "route": v}) + "\n" for k, v in routes.items())
    return output, changes


def submit(d, source):
    require(d.get("delivery") == "staged" and d["phase"] == "consumed" and d["emitted"]
            and d.get("ticket") and not d.get("submitted"), "Sin emisión pendiente de entrega.")
    if source:
        require(source.is_file() and source.stat().st_size <= MAX_BYTES, "Archivo inválido o grande.")
        with source.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
    else:
        data = sys.stdin.buffer.read(MAX_BYTES + 1)
    require(0 < len(data) <= MAX_BYTES, "Entrega de hasta 1 MiB.")
    item = contracts.parse(data.decode())
    require(type(item) is dict and set(item) == {"ticket", "files"} and item["ticket"] == d["ticket"],
            "Entrega inválida o de otra emisión.")
    raw = item["files"]
    require(type(raw) is dict and 0 < len(raw) <= 64 and set(raw) <= set(d["contract"]["allow"]),
            "Hasta 64 archivos dentro del contrato.")
    for body in raw.values():
        require(type(body) is str, "Solo archivos de texto UTF-8.")
        if body:
            s.safe_text(body, MAX_BYTES)
    output, changes = effective(d["contract"], raw)
    require(sum(len(v.encode()) for v in output.values()) <= MAX_BYTES, "Entrega transformada demasiado grande.")
    check_destinations(d, raw)
    _, base_files = contracts.blobs(Path(d["repo"]))
    require(sum(len(base_files.get(k, b"")) for k in raw) <= MAX_BYTES, "Originales de más de 1 MiB.")
    for name in raw:
        old = base_files.get(name, b"").decode()
        require("\0" not in old, "Archivo base binario.")
    require(any(base_files.get(k) != v.encode() for k, v in output.items()), "La propuesta no cambia la base.")
    if d["repair"]:
        require(output != d["staged"]["files"], "La reparación debe cambiar el resultado.")
    require(time.time() < d["expires"], "Emisión vencida. Volvé a planificar.")
    s.current(d)
    block = {"raw": raw, "files": output, "changes": changes, "ticket": d["ticket"]}
    if d.get("staged"):
        d.setdefault("prior_submissions", []).append(d["staged"])
    d.update(staged=block, submitted=True)
    s.event(d, "submit", raw=s.digest(raw), effective=s.digest(output), changes=changes)
    return {"effective": s.digest(output), "raw": s.digest(raw), "changes": changes}


def overlay(d, manifest, content):
    block = d.get("staged")
    require(block, "Primero registrá el candidato con submit.")
    require(d["manifest"] == manifest, "La base difiere de la aprobada.")
    check_destinations(d, block["files"])
    for path, body in block["files"].items():
        raw = body.encode("utf-8")
        if path in content:
            previous = content[path].decode("utf-8")
            require("\0" not in previous, "Archivo base binario.")
        mode = manifest.get(path, "0:").split(":")[0]
        manifest[path] = mode + ":" + hashlib.sha256(raw).hexdigest()
        content[path] = raw


def inspection(d, report):
    fp, changed, content = contracts.candidate(d)
    require(fp == report["candidate"], "Cambió el candidato.")
    view = {"report": s.digest(report), "candidate": fp, "files": changed}
    if d["delivery"] == "staged":
        block = d["staged"]
        before, original = contracts.blobs(Path(d["repo"]))
        require(before == d["manifest"], "Base diferente.")
        view.update(changes=block["changes"], effective_digest=s.digest(block["files"]))
        # Complete before/after text also distinguishes a missing final newline.
        view["review"] = {p: {"before": original[p].decode() if p in original else None,
                               "after": text} for p, text in block["files"].items()}
    else:
        # Include untracked files and executable bits. Display the actual content, never run a diff driver.
        require(sum(len(content.get(p, b"")) for p in changed) <= MAX_BYTES, "Inspección superior a 1 MiB.")
        view["review"] = {p: content[p].decode() if p in content else None for p in changed}
        view["base_manifest"] = {p: d["manifest"].get(p) for p in changed}
        current = contracts.blobs(Path(d["repo"]))[0]
        view["current_manifest"] = {p: current.get(p) for p in changed}
    return view
