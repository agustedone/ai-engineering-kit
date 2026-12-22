"""Local state and challenges. Cooperative controls for a trusted, single-user Mac."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
MODES = ("research", "architecture", "review", "implement", "harness", "skill",
         "plugin", "security-ai", "evaluation")
READ_ONLY = {"research", "architecture", "review"}
HEADINGS = ("Alcance", "Decisión", "Verificación", "Riesgos")


def digest(obj):
    encoded = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


def safe_text(value, limit):
    if not value.strip() or len(value.encode("utf-8")) > limit:
        raise ValueError(f"Se requiere texto de 1 a {limit} bytes.")
    if any(unicodedata.category(c) in ("Cc", "Cf", "Cs") and c not in "\n\t" for c in value):
        raise ValueError("Quitá los caracteres de control o de dirección invisibles.")
    return value


def valid_design(text):
    safe_text(text, 24000)
    if text.strip() == (ROOT / "templates/design.md").read_text(encoding="utf-8").strip():
        raise ValueError("Reemplazá la plantilla por decisiones concretas.")
    chunks = re.split(r"^## +", text, flags=re.M)[1:]
    for label in HEADINGS:
        matching = [s.partition("\n")[2] for s in chunks if s.partition("\n")[0].strip() == label]
        if len(matching) != 1 or len(matching[0].strip()) < 12:
            raise ValueError(f"Falta una sección única y desarrollada '## {label}'.")


def home():
    base = Path(os.getenv("AEK_HOME", "~/.local/share/ai-engineering-kit")).expanduser()
    if not base.is_absolute() or base.is_symlink():
        raise ValueError("AEK_HOME debe ser una ruta absoluta privada, sin enlace final.")
    base = base.resolve()
    safe_text(str(base), 4096)
    if base.is_relative_to(ROOT):
        raise ValueError("El estado debe quedar fuera del kit.")
    return base


def private(p):
    if p.is_symlink():
        raise ValueError("Directorio de estado enlazado.")
    p.mkdir(mode=0o700, parents=True, exist_ok=True)
    if p.stat().st_uid != os.getuid() or p.stat().st_mode & 0o077:
        raise ValueError(f"Se necesita un directorio personal privado (0700) en {p}.")


def git(path, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    run = subprocess.run(["git", "--no-optional-locks", "-c", "core.fsmonitor=false",
                          "-c", "core.hooksPath=/dev/null", *args],
                         env=env, cwd=path, capture_output=True, timeout=45)
    if run.returncode:
        raise ValueError(f"No se pudo ejecutar git {args[0]}. Revisá la raíz y el estado Git.")
    return run.stdout.decode("utf-8").rstrip("\n")


def snapshot(repo):
    if Path(git(repo, "rev-parse", "--show-toplevel")).resolve() != repo:
        raise ValueError("Usá la raíz de un repositorio Git.")
    dirty = git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                "--ignore-submodules=none")
    rev = git(repo, "rev-parse", "--revs-only", "HEAD")
    branch = git(repo, "rev-parse", "--symbolic-full-name", "--revs-only", "HEAD")
    if not rev:
        branch = git(repo, "symbolic-ref", "HEAD")
    return {"commit": rev or "UNBORN", "branch": branch, "dirty": bool(dirty)}


def rules(mode):
    if mode not in MODES:
        raise ValueError("Modo inválido.")
    return "\n\n".join((ROOT / "guides" / (name + ".md")).read_text(encoding="utf-8")
                       for name in ("core", mode))


def policy(mode):
    sources = [ROOT / "eng.py", *sorted((ROOT / "engine").glob("*.py"))]
    sources.extend([ROOT / "lab/cases.json", ROOT / "lab/gold.json"])
    return digest([rules(mode), *[p.read_text(encoding="utf-8") for p in sources]])


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def event(data, action, **fields):
    history = data["history"]
    item = dict(action=action, revision=data["revision"], time=now(),
                fingerprint=data.get("fingerprint"), **fields,
                previous=history[-1]["hash"] if history else None)
    history.append({**item, "hash": digest(item)})


def audit(data):
    previous = None
    for item in data["history"]:
        if item["previous"] != previous or digest({k: v for k, v in item.items() if k != "hash"}) != item["hash"]:
            raise ValueError("Historial inconsistente.")
        previous = item["hash"]
    return previous


def seal(data):
    return digest({k: v for k, v in data.items() if k != "_seal"})


def store(path, data):
    if data.get("schema") == 2:
        data["_seal"] = seal(data)
    tmp = tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False)
    try:
        with tmp:
            json.dump(data, tmp, ensure_ascii=False, indent=2)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


@contextmanager
def locked(name, create=False, target=None):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
        raise ValueError("ID de 1 a 64 caracteres, en minúsculas, números y guiones simples.")
    base = home()
    if target and (base.is_relative_to(target) or
                   target.is_relative_to(base) and not target.is_relative_to(base / "workspaces")):
        raise ValueError("No guardes el estado en el proyecto ni el proyecto en las tareas.")
    private(base)
    private(base / "tasks")
    with (base / "tasks" / (name + ".lock")).open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Ya hay otra operación para esa tarea.") from None
        path = base / "tasks" / (name + ".json")
        if path.is_symlink() or create == path.exists():
            raise ValueError("Tarea existente o ruta inválida." if create else "Tarea inexistente o inválida.")
        data = {} if create else json.loads(path.read_text(encoding="utf-8"))
        if not create and (data["id"] != name or data["schema"] not in (1, 2)):
            raise ValueError("Identidad o versión de tarea incorrecta.")
        if not create and data["schema"] == 1:
            data.update(schema=2, governance=None, phase="legacy", legacy_history=data.pop("history"),
                        history=[], grant=None, fingerprint=None)
            event(data, "import-v1:replan-required")
        elif not create:
            if data.get("_seal") != seal(data):
                raise ValueError("Estado alterado o incompleto.")
            audit(data)
        yield path, data


def init(name, mode, objective, repo, governance=None):
    from .policy import load
    safe_text(objective, 6000)
    if repo:
        repo = repo.expanduser().resolve(strict=True)
        safe_text(str(repo), 4096)
        if repo.is_relative_to(ROOT) or ROOT.is_relative_to(repo):
            raise ValueError("Usá un proyecto aparte del kit personal.")
        snapshot(repo)
    with locked(name, True, repo) as (path, data):
        policy_item = load(governance, repo or home() / "workspaces" / name)
        if not repo:
            parent = home() / "workspaces"
            private(parent)
            repo = parent / name
            repo.mkdir(mode=0o700)
            git(repo, "init", "-q")
        data.update(schema=2, governance=policy_item, id=name, mode=mode, objective=objective, repo=str(repo),
                    phase="new", revision=0, history=[], design="", fingerprint=None)
        event(data, "new")
        store(path, data)
        print(f"{name} · {mode} · {repo}\nSiguiente paso → plan {name}")


def identity(data):
    keys = ("id", "mode", "repo", "objective", "revision", "base", "policy", "design",
            "profile", "contract", "manifest", "knowledge", "resolutions", "repair", "governance", "delivery", "decision", "limits")
    return digest({key: data[key] for key in keys})


def current(data):
    from .knowledge import recheck
    from .policy import fresh
    if "delivery" not in data:
        raise ValueError("Tarea anterior a v0.3. Volvé a planificar.")
    fresh(data)
    recheck(data)
    repo = Path(data["repo"])
    if data.get("repair"):
        from .contracts import candidate
        if candidate(data)[0] != data["repair"]:
            raise ValueError("Cambió el candidato a reparar.")
        return
    if repo.resolve(strict=True) != repo or data["base"] != snapshot(repo):
        raise ValueError("Cambió la base Git. Revisá los cambios y volvé a planificar.")
    if data["base"]["dirty"]:
        raise ValueError("Implementar requiere planificar sobre una base limpia. Usá otro worktree.")
    if data["policy"] != policy(data["mode"]):
        raise ValueError("Cambió el kit. Volvé a planificar.")
    if data["manifest"] is not None:
        from .contracts import blobs
        if blobs(repo)[0] != data["manifest"]:
            raise ValueError("Cambió el contenido del proyecto.")
    if data["fingerprint"] != identity(data):
        raise ValueError("El diseño o los datos cambiaron. Volvé a planificar.")


def confirm(label, fingerprint):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Confirmá en tu terminal interactiva, sin redirecciones.")
    challenge = label + " " + fingerprint[:10]
    if input(f"Escribí {challenge} para confirmar > ") != challenge:
        raise ValueError("Sin confirmación. Nada habilitado.")


def approve(data):
    if data["phase"] != "designed" or data["mode"] in READ_ONLY:
        raise ValueError("Se necesita un diseño pendiente en una modalidad de construcción.")
    current(data)
    valid_design(data["design"])
    print(data["id"], data["mode"], data["repo"], data["base"], sep="\n")
    print(data["objective"], data["design"], sep="\n\n")
    print(json.dumps({k: data[k] for k in ("delivery", "decision", "limits", "profile", "contract", "repair", "resolutions", "governance")}, indent=2))
    print("Memoria local seleccionada", list(data["knowledge"]["notes"]))
    print("Una emisión durante 60 minutos. El cliente interactivo conserva sus permisos externos.")
    if not data["contract"]:
        raise ValueError("Contrato obligatorio.")
    confirm("APROBAR", data["fingerprint"])
    current(data)
    data.update(phase="approved", grant=data["fingerprint"], expires=int(time.time())+3600)
    event(data, "approve", expires=data["expires"])
