"""Reproducible, synthetic decision support. No external integrations."""
import json
import sys
from pathlib import Path
from .state import ROOT

LAB = ROOT / "lab"
ROUTES = {"NORMAL", "PRIORITY", "REVIEW"}


def pairs(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Clave JSON duplicada.")
    return result


def read_predictions(raw, ids):
    if len(raw.encode("utf-8")) > 65536:
        raise ValueError("Demasiados datos.")
    out = {}
    for idx, line in enumerate(raw.splitlines(), 1):
        row = json.loads(line, object_pairs_hook=pairs)
        if (type(row) is not dict or set(row) != {"id", "route"}
                or not all(isinstance(v, str) for v in row.values())
                or row["id"] not in ids or row["id"] in out or row["route"] not in ROUTES):
            raise ValueError(f"Fila {idx} inválida, extra o repetida.")
        out[row["id"]] = row["route"]
    if set(out) != set(ids):
        raise ValueError("Cobertura incompleta. Faltan " + ", ".join(sorted(set(ids) - set(out))))
    return out


def route(case, suggestion="NORMAL"):
    if case["severity"] == "critical":
        return "PRIORITY"
    if case["severity"] != "standard" or case["evidence"] != "fresh":
        return "REVIEW"
    return suggestion if suggestion in ROUTES else "REVIEW"


def score(gold, choices):
    priority = {i for i, label in gold.items() if label == "PRIORITY"}
    flagged = {i for i, label in choices.items() if label == "PRIORITY"}
    missed = [i for i in gold if gold[i] != "NORMAL" and choices[i] == "NORMAL"]
    return dict(exact=sum(choices[i] == v for i, v in gold.items()), n=len(gold),
                priority_hits=len(priority & flagged), priorities=len(priority),
                false_priorities=len(flagged - priority), review=list(choices.values()).count("REVIEW"),
                unsafe_normal=missed, disagreements=[i for i in gold if choices[i] != gold[i]])


def run(args):
    cases = json.loads((LAB / "cases.json").read_text(encoding="utf-8"))
    if args.command == "cases":
        print((LAB / "brief.md").read_text(encoding="utf-8"))
        for case in cases:
            print(json.dumps(case, ensure_ascii=False))
        return 0
    gold = json.loads((LAB / "gold.json").read_text(encoding="utf-8"), object_pairs_hook=pairs)
    if {r["id"] for r in cases} != set(gold) or len(gold) != len(cases) or not set(gold.values()) <= ROUTES:
        raise ValueError("Fixtures no alineados.")
    demo = args.command == "demo"
    if demo:
        print("SIMULACIÓN LOCAL · sin llamadas a modelos ni servicios")
        raw = (LAB / "simulated.jsonl").read_text(encoding="utf-8")
    elif args.file == "-":
        raw = sys.stdin.read(65537)
    else:
        with Path(args.file).open(encoding="utf-8") as stream:
            raw = stream.read(65537)
    proposed = read_predictions(raw, gold)
    baseline = {c["id"]: route(c) for c in cases}
    guarded = {c["id"]: route(c, proposed[c["id"]]) for c in cases}
    for name, answers in (("Reglas", baseline), ("Propuesta", proposed), ("Combinación", guarded)):
        r = score(gold, answers)
        print(f"{name:12} Aciertos {r['exact']}/{r['n']} · Prioritarios {r['priority_hits']}/{r['priorities']}"
              f" · Prioridades falsas {r['false_priorities']} · Revisión {r['review']}"
              f" · NORMAL indebido {len(r['unsafe_normal'])}")
        print(" " * 13 + "Diferencias " + (", ".join(r["disagreements"]) or "ninguna"))
    print("Reglas que corrigen o reemplazan la propuesta en",
          ", ".join(i for i in gold if proposed[i] != guarded[i]) or "ningún caso")
    if demo:
        from reference.verificar_controlador import main
        print("\nModelo finito independiente · control de evidencia")
        main()
        return 0
    return int(guarded != gold)
