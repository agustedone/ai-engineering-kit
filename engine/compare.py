"""Paired, offline evaluation of two decision-support processes on the same records."""
import json
import math
from pathlib import Path
import re
from .lab import pairs, ROUTES, score

FIELDS = {"route", "minutes", "cost_usd", "latency_ms"}


def rows(stream):
    cases = {}
    for number, line in enumerate(stream, 1):
        if len(line) > 4096:
            raise ValueError(f"Fila demasiado larga en {number}.")
        item = json.loads(line, object_pairs_hook=pairs)
        if (type(item) != dict or set(item) != {"id", "gold", "base", "candidate"}
                or type(item["id"]) != str or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", item["id"])
                or item["id"] in cases or type(item["gold"]) != str or item["gold"] not in ROUTES):
            raise ValueError(f"Identidad o etiqueta inválida en fila {number}.")
        for arm in ("base", "candidate"):
            data = item[arm]
            if (type(data) != dict or set(data) != FIELDS or type(data["route"]) != str
                    or data["route"] not in ROUTES):
                raise ValueError(f"Resultado inválido en fila {number}.")
            for k in FIELDS - {"route"}:
                v = data[k]
                if type(v) not in (int, float) or not 0 <= v < 1e18:
                    raise ValueError(f"Medida inválida en fila {number}.")
        cases[item["id"]] = item
    if not cases:
        raise ValueError("Falta el conjunto pareado.")
    return cases


def evaluate(cases):
    """Descriptive statistics only. The caller owns gold quality and pairing."""
    gold = {k: v["gold"] for k, v in cases.items()}
    result = {}
    for arm in ("base", "candidate"):
        trials = [v[arm] for v in cases.values()]
        selected = {k: v[arm]["route"] for k, v in cases.items()}
        r = score(gold, selected)
        auto = len(gold) - r["review"]
        wrong = sum(v != "REVIEW" and v != gold[k] for k, v in selected.items())
        latency = sorted(v["latency_ms"] for v in trials)
        r.update(non_deferred=auto, error_non_deferred=(wrong / auto if auto else None),
                 priority_to_normal=[i for i in gold if gold[i] == "PRIORITY" and selected[i] == "NORMAL"],
                 priority_to_review=[i for i in gold if gold[i] == "PRIORITY" and selected[i] == "REVIEW"],
                 total_minutes=round(math.fsum(v["minutes"] for v in trials), 6),
                 total_cost_usd=round(math.fsum(v["cost_usd"] for v in trials), 8),
                 latency_p95_ms=latency[math.ceil(.95 * len(trials)) - 1])
        result[arm] = r
    before, after = (set(r["disagreements"]) for r in result.values())
    result.update(recovered=sorted(before - after), regressed=sorted(after - before),
                  remaining_errors=sorted(before & after),
                  net_human_minutes_saved=round(result["base"]["total_minutes"] -
                                               result["candidate"]["total_minutes"], 6))
    return result


def report(path: Path):
    with path.open(encoding="utf-8") as stream:
        print(json.dumps(evaluate(rows(stream)), indent=2, allow_nan=False))
