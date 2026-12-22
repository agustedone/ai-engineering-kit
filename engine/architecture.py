"""Assess comparable quality scenarios. No claim of factual correctness of supplied measurements."""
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


def assess(record):
    require(type(record) is dict and set(record) == TEXT | {"chosen", "scenarios", "options"},
            "Usá el esquema de examples/architecture.json.")
    for field in TEXT | {"chosen"}:
        text(record[field])
    options, scenarios = record["options"], record["scenarios"]
    require(type(options) is dict and 2 <= len(options) <= 10 and
            type(scenarios) is dict and 2 <= len(scenarios) <= 16, "Faltan alternativas o escenarios.")
    chosen = record["chosen"]
    require(chosen in options, "Alternativa seleccionada desconocida.")
    for key, c in scenarios.items():
        text(key)
        require(type(c) is dict and set(c) == {"stimulus", "unit", "direction", "limit"}
                and c["direction"] in ("min", "max"), "Escenario incompleto.")
        text(c["stimulus"])
        text(c["unit"])
        number(c["limit"])
    violations, estimates, scores = {}, [], {}
    for name, row in options.items():
        text(name)
        require(type(row) is dict and set(row) == set(scenarios), "Compará los mismos escenarios.")
        violations[name], scores[name] = [], {}
        for key, value in row.items():
            require(type(value) is dict and set(value) == {"value", "source", "basis"}
                    and value["basis"] in ("measured", "estimate"), "Falta procedencia.")
            text(value["source"])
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
            "scope": "declared trade-offs only", "record": s.digest(record), "chosen": chosen,
            "violations": violations, "dominated_by": dominated, "estimates": estimates}
