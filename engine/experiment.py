"""Offline paired-study design. Planning inputs must precede held-out outcomes."""
from math import fsum
import random
import secrets
from .contracts import parse, require
from .knowledge import safe_id
from . import state as s


def power(n, discordance, effect):
    """Two-sided exact conditional McNemar rejection probability at alpha .05.

    Mix over the count of discordant tasks. For each count, enumerate the exact
    null tail in integers and the alternative probability via Bernoulli recurrence.
    """
    require(type(n) is int and 1 <= n <= 2000 and
            all(type(x) in (float, int) and 0 <= x <= 1 for x in (discordance, effect))
            and effect <= discordance, "Usá 1 a 2000 pares y 0 <= efecto <= discordancia <= 1.")
    if not discordance:
        return 0.0
    q = (1 + effect/discordance)/2
    count, alt, rejection = [1.0], [1.0], [0.0]
    for m in range(1, n+1):
        for row, prob in ((count, discordance), (alt, q)):
            row.append(0.0)
            for j in range(m, 0, -1):
                row[j] = row[j]*(1-prob) + row[j-1]*prob
            row[0] *= 1-prob
        term, acc, cutoff = 1, 0, -1
        for j in range(m//2+1):
            acc += term
            if 40*acc > (1 << m):
                break
            cutoff = j
            term = term*(m-j)//(j+1)
        rejection.append(fsum(alt[:cutoff+1]) + fsum(alt[m-cutoff:]))
    return min(1.0, fsum(a*b for a,b in zip(count, rejection)))


def protocol(path):
    require(path.is_file() and path.stat().st_size <= 262144, "Protocolo demasiado grande.")
    p = parse(path.read_text(encoding="utf-8"))
    base = {"baseline", "variant", "assessor", "intervention", "source", "planned_ids",
            "min_gain", "max_minutes", "max_cost_usd", "critical_ids"}
    require(type(p) is dict and set(p) - {"planning"} == base and p["source"] in ("synthetic", "field"),
            "Protocolo inválido.")
    for field in ("baseline", "variant", "assessor", "intervention"):
        require(type(p[field]) is str and 0 < len(p[field].strip()) <= 500, "Descripción inválida.")
    require(p["baseline"].strip() != p["variant"].strip(), "Brazos duplicados.")
    for name in ("planned_ids", "critical_ids"):
        ids = p[name]
        require(type(ids) is list and len(ids) <= 2000 and all(safe_id(k) for k in ids)
                and len(ids) == len(set(ids)), "IDs inválidos o repetidos.")
    require(p["planned_ids"] and set(p["critical_ids"]) <= set(p["planned_ids"]), "IDs sin plan.")
    for key in ("min_gain", "max_minutes", "max_cost_usd"):
        require(type(p[key]) in (int, float) and 0 <= p[key] <= 1e15, "Umbral inválido.")
    require(p["min_gain"] <= 1, "Ganancia en fracción.")
    if "planning" in p or p["source"] == "field":
        cfg = p.get("planning")
        require(type(cfg) is dict and set(cfg) == {"discordance", "target_power", "pilot", "versions",
                "stop_rule", "unit", "blinding"}, "Falta el diseño de campo.")
        for name in ("pilot", "versions", "stop_rule", "unit", "blinding"):
            require(type(cfg[name]) is str and s.safe_text(cfg[name], 1024), "Falta contexto del estudio.")
        require(type(cfg["target_power"]) in (float, int) and 0 < cfg["target_power"] < 1
                and type(cfg["discordance"]) in (float, int)
                and 0 < p["min_gain"] <= cfg["discordance"] <= 1, "Objetivo de potencia inválido.")
    return p


def register(path):
    p = protocol(path)
    ids = sorted(p["planned_ids"])
    rng = random.Random(secrets.randbits(128))
    rng.shuffle(ids)
    first = rng.randrange(2)
    schedule = [{"task": key, "first": ("baseline","variant")[(i+first)%2]}
                for i, key in enumerate(ids)]
    receipt = {"protocol_digest": s.digest(p), "created_utc": s.now(), "schedule": schedule}
    if "planning" in p:
        cfg = p["planning"]
        predicted = power(len(ids), cfg["discordance"], p["min_gain"])
        receipt.update(planned_power=predicted, target_met=predicted >= cfg["target_power"])
    return {**receipt, "receipt_digest": s.digest(receipt)}


def check_registration(p, path):
    require(path and path.is_file() and path.stat().st_size <= 524288, "Falta el registro previo.")
    record = parse(path.read_text(encoding="utf-8"))
    require(type(record) is dict, "Registro inválido.")
    stamp = record.pop("receipt_digest", None)
    require(stamp == s.digest(record) and record.get("protocol_digest") == s.digest(p),
            "El protocolo o registro cambió.")
    order = record.get("schedule")
    require(type(order) is list and all(type(x) is dict and type(x.get("task")) is str and
            x.get("first") in ("baseline", "variant") for x in order)
            and sorted(x["task"] for x in order) == sorted(p["planned_ids"]), "Secuencia inválida.")
    require(type(record.get("created_utc")) is str, "Falta el momento de registro.")
    if "planning" in p:
        cfg = p["planning"]
        value = power(len(order), cfg["discordance"], p["min_gain"])
        require(record.get("planned_power") == value and record.get("target_met") is (value >= cfg["target_power"]),
                "Potencia declarada incompatible.")
    return {"receipt_digest": stamp, "target_met": record.get("target_met"), "time_attested": False}
