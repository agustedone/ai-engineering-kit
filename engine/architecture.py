"""Assess comparable quality scenarios. No claim of factual correctness of supplied measurements."""
import re
import unicodedata
from . import state as s
from .contracts import require, parse

TEXT = {"problem", "owner", "boundary", "rollback", "failure_mode", "falsifier", "rationale", "counterevidence"}


def read(path):
    require(path.is_file() and path.stat().st_size <= 32768, "Decisión de hasta 32 KiB.")
    return parse(path.read_text(encoding="utf-8"))


def text(x):
    require(type(x) is str and s.safe_text(x, 2048), "Se necesita texto con evidencia.")


def number(x):
    require(type(x) in (int, float) and abs(x) <= 1e15, "Medida fuera del intervalo.")


def label(value):
    text(value)
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def unique(mapping):
    require(len({label(name) for name in mapping}) == len(mapping), "Etiqueta ambigua o repetida.")


def assess(record, contract=None):
    require(type(record) is dict and set(record) == TEXT | {"chosen", "scenarios", "options"},
            "Usá el esquema de examples/architecture.json.")
    for field in TEXT | {"chosen"}:
        text(record[field])
    options, scenarios = record["options"], record["scenarios"]
    require(type(options) is dict and 2 <= len(options) <= 10 and
            type(scenarios) is dict and 2 <= len(scenarios) <= 16, "Faltan alternativas o escenarios.")
    unique(options)
    unique(scenarios)
    require(len({s.digest(row) for row in options.values()}) == len(options),
            "Alternativas duplicadas. Documentá evidencia independiente incluso en un empate.")
    trace, pending = {}, []
    known = {c["id"] for c in contract["checks"]} if contract else set()
    chosen = record["chosen"]
    require(chosen in options, "Alternativa seleccionada desconocida.")
    for key, c in scenarios.items():
        text(key)
        require(type(c) is dict and set(c) - {"trace"} == {"stimulus", "unit", "direction", "limit"}
                and c["direction"] in ("min", "max"), "Escenario incompleto.")
        text(c["stimulus"])
        text(c["unit"])
        number(c["limit"])
        if "trace" in c:
            t = c["trace"]
            require(type(t) is dict and set(t) == {"control", "experiment", "residual_risk", "reversal"},
                    "Trazabilidad incompleta.")
            for field in t:
                text(t[field])
            if t["control"] != "manual":
                require(re.fullmatch(r"[A-Za-z0-9_-]{1,40}", t["control"]), "ID de control inválido.")
                if contract:
                    require(t["control"] in known, "La decisión exige un control ausente del contrato.")
            trace[key] = t
        if key not in trace or trace[key]["control"] not in known:
            pending.append(key)
    violations, estimates, scores = {}, [], {}
    for name, row in options.items():
        text(name)
        require(type(row) is dict and set(row) == set(scenarios), "Compará los mismos escenarios.")
        violations[name], scores[name] = [], {}
        for key, value in row.items():
            require(type(value) is dict and set(value) - {"unit", "artifact_sha256"} == {"value", "source", "basis"}
                    and value["basis"] in ("measured", "estimate"), "Falta procedencia.")
            origin = label(value["source"])
            require(len(origin) >= 8 and origin not in ("pendiente", "unverified", "placeholder", "desconocido"),
                    "La fuente debe permitir localizar la observación o el supuesto.")
            require(value.get("unit", scenarios[key]["unit"]) == scenarios[key]["unit"],
                    "Unidades incompatibles. Declaralas y convertí antes de comparar.")
            if value["basis"] == "measured" or "artifact_sha256" in value:
                h = value.get("artifact_sha256")
                require("unit" in value and type(h) is str and re.fullmatch("[0-9a-f]{64}", h),
                        "La medición exige unidad y huella del artefacto de evidencia.")
            number(value["value"])
            if value["basis"] == "estimate":
                estimates.append([name, key])
            c = scenarios[key]
            sign = 1 if c["direction"] == "min" else -1
            scores[name][key] = sign * value["value"]
            if scores[name][key] < sign * c["limit"]:
                violations[name].append(key)
    best = scores[chosen]
    dominated = [name for name, row in scores.items() if row != best
                 and all(row[k] >= best[k] for k in best)]
    return {"status": "HOLD" if violations[chosen] or dominated else "PASS",
            "trace": trace, "pending_review": pending, "source_validation": "operator_required",
            "production_authorized": False, "tied": [k for k in scores if k != chosen and scores[k] == best],
            "scope": "declared trade-offs only", "record": s.digest(record), "chosen": chosen,
            "violations": violations, "dominated_by": dominated, "estimates": estimates}
