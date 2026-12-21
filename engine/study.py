"""Offline paired experiments. One unit per independent task, not per generation."""
import json
import math
from .contracts import parse, require
from .knowledge import safe_id
from .state import digest

PILLARS = ("model", "memory", "tools", "environment")
STATES = ("PASS", "FAIL", "UNKNOWN")


def interval(k, n):
    if not n:
        return None
    z = 1.95996398454
    p = k / n
    center = (p + z*z/(2*n)) / (1 + z*z/n)
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return [round(max(0.0, center-half), 5), round(min(1.0, center+half), 5)]


def analyze(lines):
    cases = {}
    for line in lines:
        require(len(line) < 16384, "Fila demasiado extensa.")
        item = parse(line)
        require(type(item) is dict and set(item) == {"id", "baseline", "variant"}, "Fila sin par.")
        key = safe_id(item["id"])
        require(key not in cases, "Caso repetido.")
        for arm in ("baseline", "variant"):
            row = item[arm]
            require(type(row) is dict and set(row) == set(PILLARS) |
                    {"decision", "gold", "judge", "reverse", "cost_usd", "minutes"}, "Faltan métricas.")
            require(all(row[field] in STATES for field in (*PILLARS, "decision", "gold", "judge", "reverse")),
                    "Usá PASS, FAIL o UNKNOWN.")
            for field in ("cost_usd", "minutes"):
                require(type(row[field]) in (int, float) and 0 <= row[field] < 1e15, "Medida inválida.")
        cases[key] = item
    require(cases, "Conjunto vacío.")
    report = {"cases": len(cases), "dataset": digest(cases)}
    wins = {}
    for arm in ("baseline", "variant"):
        data = {k: item[arm] for k, item in cases.items()}
        accepted = {k for k, v in data.items() if v["decision"] == "PASS"}
        correct = {k for k in accepted if data[k]["gold"] == "PASS" and all(
            data[k][field] == "PASS" for field in PILLARS)}
        known = [row for row in data.values() if row["gold"] != "UNKNOWN"]
        scored = [r for r in known if r["judge"] != "UNKNOWN"]
        wins[arm] = correct
        cost = sum(v["cost_usd"] for v in data.values())
        report[arm] = {
            "verified_successes": len(correct),
            "success_wilson95_if_iid": interval(len(correct), len(data)),
            "unsupported_or_incorrect_accepts": sorted(accepted - correct),
            "false_accepts_vs_gold": sorted(k for k in accepted if data[k]["gold"] == "FAIL"),
            "abstentions": sum(v["decision"] == "UNKNOWN" for v in data.values()),
            "pillars": {field: {status: sum(row[field] == status for row in data.values())
                                for status in STATES} for field in PILLARS},
            "judge": {"adjudicated": len(known), "scored": len(scored),
                      "agreements": sum(r["gold"] == r["judge"] for r in scored),
                      "false_passes": sum(r["gold"] == "FAIL" and r["judge"] == "PASS" for r in scored),
                      "order_changes": sum(r["judge"] != r["reverse"] for r in data.values())},
            "cost_usd": round(cost, 8), "cost_per_success": round(cost/len(correct), 8) if correct else None,
            "minutes": round(sum(v["minutes"] for v in data.values()), 4)}
    report["recovered"] = sorted(wins["variant"] - wins["baseline"])
    report["regressed"] = sorted(wins["baseline"] - wins["variant"])
    return report


def panel(d, paths):
    """Human-mediated read-only reviewers. A vote never grants approval."""
    from .evidence import active
    result = active(d)
    require(result["status"] == "PASS", "Primero resolvé los controles del contrato.")
    roles = {"correctness": "Buscá un contraejemplo al contrato, casos límite y omisiones en las pruebas.",
             "operations": "Revisá permisos, exposición de datos, consumo de recursos y recuperación."}
    token = digest(result)
    if not paths:
        for role, prompt in roles.items():
            print(json.dumps({"role": role, "evidence": token, "candidate": result["candidate"],
                              "instruction": "Solo lectura. Sin acciones externas. " + prompt,
                              "output": {"role": role, "evidence": token, "verdict": "PASS|FAIL|UNKNOWN",
                                         "finding": "justificación concreta con ubicación"}}, ensure_ascii=False))
        return None
    require(len(paths) == len(roles), "Se requieren dos informes.")
    out = {}
    for path in paths:
        require(path.stat().st_size < 16384, "Informe demasiado extenso.")
        item = parse(path.read_text(encoding="utf-8"))
        require(type(item) is dict and set(item) == {"role", "evidence", "finding", "verdict"} and
                all(type(x) is str for x in item.values()) and item["role"] in roles and
                item["role"] not in out and item["evidence"] == token and item["verdict"] in STATES and
                item["finding"].strip(), "Revisión inválida, repetida o sobre otra evidencia.")
        out[item["role"]] = {"verdict": item["verdict"], "receipt": digest(item)}
    return {"evidence": token, "reviews": out,
            "status": "PASS" if all(r["verdict"] == "PASS" for r in out.values()) else "HOLD"}
