"""Optional organizational envelope. It can narrow the personal workflow only."""
import time
from pathlib import Path
from .contracts import parse, require
from .state import digest, safe_text

FIELDS = {"owner", "data_class", "expires_utc", "clients", "models", "panel", "repairs", "isolation"}


def load(path, repo):
    if path is None:
        return None
    path = path.expanduser().resolve(strict=True)
    require(not path.is_relative_to(repo) and path.is_file() and path.stat().st_size <= 8192,
            "El archivo de política debe estar fuera del proyecto y tener hasta 8 KiB.")
    data = parse(path.read_text(encoding="utf-8"))
    require(type(data) is dict and FIELDS <= set(data) <= FIELDS | {"allow_direct", "verification_limit"}, "Campos inválidos en la política.")
    require(type(data.get("allow_direct", False)) is bool and
            type(data.get("verification_limit", 2)) is int and data.get("verification_limit", 2) in (1, 2),
            "Política de entrega inválida.")
    for key in ("owner", "data_class"):
        require(type(data[key]) is str and safe_text(data[key], 200), "Falta propietario o clasificación.")
    require(type(data["clients"]) is list and data["clients"] and
            all(x in ("text", "codex", "claude") for x in data["clients"]), "Clientes inválidos.")
    require(type(data["models"]) is list and all(type(m) is str and m for m in data["models"]),
            "Lista de modelos inválida.")
    require(type(data["repairs"]) is int and 0 <= data["repairs"] <= 2 and type(data["panel"]) is bool
            and type(data["expires_utc"]) is int and data["expires_utc"] > time.time()
            and data["isolation"] in ("data-only", "allow-sandbox", "require-sandbox"),
            "Política vencida o límites inválidos.")
    return {"path": str(path), "rules": data}


def fresh(d):
    spec = d.get("governance")
    if spec:
        latest = load(Path(spec["path"]), Path(d["repo"]))
        require(digest(spec) == digest(latest), "Cambió la política. Creá una tarea nueva.")
        return spec["rules"]
    return None


def enforce(d, agent, model, contract=None, submitting=False):
    rules = fresh(d)
    if rules:
        if submitting and d["delivery"] == "direct":
            require(rules.get("allow_direct", False), "La política prohíbe la edición directa.")
        require((agent or "text") in rules["clients"], "Cliente fuera de la política.")
        if agent and agent != "text":
            require(model in rules["models"], "Indicá un modelo explícitamente permitido.")
        if submitting:
            require(contract, "La política exige un contrato.")
            dynamic = any(c["kind"] == "sandbox-json" for c in contract["checks"])
            require(rules["isolation"] != "data-only" or not dynamic, "La política excluye ejecución dinámica.")
            require(rules["isolation"] != "require-sandbox" or dynamic, "La política exige una prueba aislada.")


def budget(d):
    return (d.get("governance") or {}).get("rules", {}).get("repairs", 2)
