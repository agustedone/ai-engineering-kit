"""Offline paired experiments. One unit per independent task, not per generation."""
import json
import math
import random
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


def paired(cases, wins):
    """Variant minus baseline, resampling matched tasks together."""
    positive = len(wins["variant"] - wins["baseline"])
    negative = len(wins["baseline"] - wins["variant"])
    discordant = positive + negative
    p = None
    if discordant:
        tail, mass = 1, 1
        for j in range(1, min(positive, negative)+1):
            mass = mass * (discordant-j+1) // j
            tail += mass
        p = min(1, (2*tail) / (1 << discordant))
    rows = []
    for key in sorted(cases):
        sample = cases[key]
        rows.append((int(key in wins["variant"])-int(key in wins["baseline"]),
                     sample["variant"]["minutes"] - sample["baseline"]["minutes"],
                     sample["variant"]["cost_usd"] - sample["baseline"]["cost_usd"]))
    size = len(rows)
    output = {"both_verified": len(wins["variant"] & wins["baseline"]),
              "neither_verified": size-len(wins["variant"] | wins["baseline"]),
              "discordant": discordant, "mcnemar_exact_two_sided": p,
              "independent_task_assumption": True, "bootstrap_replicates": 2000, "seed": 730}
    rng = random.Random(730)
    distributions = [[], [], []]
    for _ in range(output["bootstrap_replicates"]):
        sample = rng.choices(rows, k=size)
        for dist, values in zip(distributions, zip(*sample)):
            dist.append(math.fsum(values)/size)
    for key, values, dist in zip(("verified_rate", "minutes", "cost_usd"), zip(*rows), distributions):
        dist.sort()
        output[key] = {"mean_delta": math.fsum(values)/size,
                       "exploratory_percentile95": [dist[49], dist[1949]] if dist[0] != dist[-1] else None}
    return output


def protocol_check(path, cases, report):
    require(path.is_file() and path.stat().st_size <= 262144, "Protocolo demasiado grande.")
    p = parse(path.read_text(encoding="utf-8"))
    fields = {"baseline", "variant", "assessor", "intervention", "source", "planned_ids",
              "min_gain", "max_minutes", "max_cost_usd", "critical_ids"}
    require(type(p) is dict and set(p) == fields and p["source"] in ("synthetic", "field"),
            "Protocolo inválido.")
    for field in ("baseline", "variant", "assessor", "intervention"):
        require(type(p[field]) is str and 0 < len(p[field].strip()) <= 500, "Descripción inválida.")
    for name in ("planned_ids", "critical_ids"):
        ids = p[name]
        require(type(ids) is list and all(type(k) is str for k in ids)
                and len(ids) == len(set(ids)), "IDs inválidos o repetidos.")
    require(set(p["planned_ids"]) == set(cases) and set(p["critical_ids"]) <= set(cases),
            "Faltan pares planificados o aparecen casos extra.")
    for key in ("min_gain", "max_minutes", "max_cost_usd"):
        require(type(p[key]) in (int, float) and 0 <= p[key] <= 1e15, "Umbral inválido.")
    require(p["min_gain"] <= 1, "Ganancia en fracción.")
    stops = []
    for arm in ("baseline", "variant"):
        if set(report[arm]["unsupported_or_incorrect_accepts"]) & set(p["critical_ids"]):
            stops.append(arm + ":critical-acceptance")
        for key in ("minutes", "cost_usd"):
            if math.fsum(v[arm][key] for v in cases.values()) > p["max_"+key]:
                stops.append(arm + ":" + key)
    return {"protocol_digest": digest(p), "source_declared": p["source"], "stop_reasons": stops,
            "observed_gain_meets_minimum": report["paired"]["verified_rate"]["mean_delta"] >= p["min_gain"],
            "decision": "STOP" if stops else "HUMAN_REVIEW"}


def analyze(lines, protocol=None):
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
        require(len(cases) < 2000, "Máximo 2000 pares por estudio local.")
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
            "minutes_per_success": math.fsum(v["minutes"] for v in data.values())/len(correct) if correct else None,
            "minutes": round(sum(v["minutes"] for v in data.values()), 4)}
    report["recovered"] = sorted(wins["variant"] - wins["baseline"])
    report["regressed"] = sorted(wins["baseline"] - wins["variant"])
    report["paired"] = paired(cases, wins)
    if protocol:
        report["protocol"] = protocol_check(protocol, cases, report)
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
                              "output": {"reviewer": "reviewer-id", "role": role, "evidence": token, "verdict": "PASS|FAIL|UNKNOWN",
                                         "finding": "justificación concreta con ubicación"}}, ensure_ascii=False))
        return None
    require(len(paths) == len(roles), "Se requieren dos informes.")
    out = {}
    for path in paths:
        require(path.stat().st_size < 16384, "Informe demasiado extenso.")
        item = parse(path.read_text(encoding="utf-8"))
        require(type(item) is dict and set(item) == {"reviewer", "role", "evidence", "finding", "verdict"} and
                all(type(x) is str for x in item.values()) and item["role"] in roles and
                item["role"] not in out and item["evidence"] == token and item["verdict"] in STATES and
                item["finding"].strip(), "Revisión inválida, repetida o sobre otra evidencia.")
        reviewer = safe_id(item["reviewer"])
        require(reviewer != "reviewer-id" and reviewer not in [v["reviewer"] for v in out.values()],
                "Ingresá dos identidades declaradas diferentes.")
        require(item["finding"] != "justificación concreta con ubicación", "Completá el hallazgo.")
        out[item["role"]] = {"reviewer": reviewer, "verdict": item["verdict"], "receipt": digest(item),
                             "finding": item["finding"][:1200]}
    return {"evidence": token, "reviews": out,
            "status": "PASS" if all(r["verdict"] == "PASS" for r in out.values()) else "HOLD"}
