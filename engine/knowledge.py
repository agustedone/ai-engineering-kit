"""Local human-reviewed knowledge scoped to a single repository. No implicit ingestion."""
import json
from pathlib import Path
import re
import time
import sys
from . import state as s, package
from .contracts import require

ACTIONS = {"propose", "promote", "forget", "recall", "trust", "material", "untrust"}


def safe_id(name):
    require(type(name) is str and re.fullmatch("[a-z0-9][a-z0-9-]{0,47}", name), "ID local inválido.")
    return name


def notes(d):
    folder = s.home() / "knowledge"
    s.private(folder)
    folder = folder / s.digest(d["repo"])
    s.private(folder)
    return folder


def load(d, key):
    path = notes(d) / (safe_id(key) + ".json")
    require(not path.is_symlink() and path.is_file(), "Falta la lección local.")
    item = json.loads(path.read_text(encoding="utf-8"))
    require(item["id"] == key and item["state"] == "reviewed" and item["expiry"] > time.time(),
            "Lección pendiente, vencida o retirada.")
    return item


def recall(d, keys, graph):
    selected = {}
    for key in keys:
        selected[key] = load(d, key)
    if graph:
        for item in list(selected.values()):
            for link in item["links"]:
                selected[link] = load(d, link)
    require(len(selected) <= 6, "Máximo seis lecciones por encargo.")
    return selected


def bundle(path):
    require(not path.is_symlink(), "Paquete enlazado.")
    path = path.resolve(strict=True)
    require(path.is_dir(), "Se requiere una carpeta.")
    files = {}
    for f in path.rglob("*"):
        require(not f.is_symlink() and (f.is_dir() or f.is_file()), "Recurso no permitido.")
        if f.is_file():
            require(len(files) < 64 and f.stat().st_size <= 131072, "Paquete demasiado grande.")
            files[f.relative_to(path).as_posix()] = s.safe_text(f.read_text(encoding="utf-8"), 131072)
    package.check(path)
    instructions = {p: value for p, value in files.items() if p.split("/")[-1] == "SKILL.md"}
    require(len(instructions) > 0, "Sin instrucciones.")
    return s.digest(files), instructions


def material(d, for_plan=False):
    policy = d.get("trust")
    require(policy and policy["expiry"] > time.time(), "Paquete ausente o caducado.")
    digest, instructions = bundle(Path(policy["path"]))
    require(digest == policy["digest"], "Cambió el paquete. Confianza suspendida.")
    if for_plan:
        require(policy["tier"] in ("T3", "T4"), "El nivel prohíbe adjuntar instrucciones.")
        require(len(json.dumps(instructions)) <= 10000, "Instrucciones demasiado extensas.")
        if policy["tier"] == "T3":
            print(json.dumps(instructions), file=sys.stderr)
            s.confirm("ADJUNTAR", digest)
    elif policy["tier"] == "T1":
        return {k: v.splitlines()[1:3] for k, v in instructions.items()}
    return instructions


def recheck(d):
    for key, item in d["knowledge"]["notes"].items():
        require(load(d, key) == item, "La memoria cambió. Volvé a planificar.")
    if d["knowledge"].get("bundle"):
        require(d["trust"] == d["knowledge"]["policy"] and material(d) == d["knowledge"]["bundle"],
                "La confianza cambió. Volvé a planificar.")


def execute(args, file, d):
    action = args.command
    if action in ("propose", "promote", "forget"):
        key = safe_id(args.key)
        path = notes(d) / (key + ".json")
        require(not path.is_symlink(), "Registro enlazado.")
        if action == "propose":
            require(not path.exists(), "ID reservado. Creá otra revisión.")
            item = {"id": key, "state": "pending", "task": d["id"], "source": s.audit(d),
                    "kind": args.kind, "text": s.safe_text(args.text, 1200),
                    "regression": s.safe_text(args.test, 1000),
                    "links": [safe_id(k) for k in args.link]}
            require(key not in item["links"] and len(item["links"]) <= 5, "Relaciones inválidas.")
            s.store(path, item)
        else:
            item = json.loads(path.read_text(encoding="utf-8"))
            require(item["state"] == ("pending" if action == "promote" else "reviewed"),
                    "Estado incompatible.")
            if action == "promote":
                for k in item["links"]:
                    load(d, k)
                item.update(state="reviewed", evidence=s.safe_text(args.evidence, 1000),
                            expiry=int(time.time()) + args.days * 86400)
                print(json.dumps(item, ensure_ascii=False, indent=2))
                s.confirm("PROMOVER", s.digest(item))
            else:
                item = {"id": key, "state": "retired", "time": s.now()}
            s.store(path, item)
        s.event(d, action, note=key, record=s.digest(item))
    elif action == "recall":
        require(not args.compare or (args.relevant and not args.graph), "Usá --compare con --relevant y sin --graph.")
        def evaluate(graph):
            data = recall(d, args.key, graph)
            if not args.relevant:
                return data
            reference = {safe_id(k) for k in args.relevant}
            hits = reference & set(data)
            return {"hits": sorted(hits), "extra": sorted(set(data)-reference),
                    "missing": sorted(reference-set(data)), "recall": len(hits)/len(reference),
                    "precision": len(hits)/len(data), "context_bytes": len(json.dumps(data, ensure_ascii=False).encode())}
        data = {"direct": evaluate(False), "one_hop": evaluate(True)} if args.compare else evaluate(args.graph)
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    elif action == "trust":
        require(d["phase"] in ("new", "planned", "revoked"), "Asigná confianza antes del diseño.")
        digest, _ = bundle(args.directory)
        item = dict(path=str(args.directory.resolve()), tier=args.tier, digest=digest,
                    source=s.safe_text(args.source, 500), expiry=int(time.time())+args.days*86400)
        print(json.dumps(item, indent=2))
        if args.tier != "T1":
            s.confirm("CONFIAR", s.digest(item))
        d["trust"] = item
        s.event(d, "trust", tier=item["tier"], package=digest)
    elif action == "untrust":
        d.update(trust=None, phase="revoked", grant=None)
        s.event(d, "untrust")
    elif action == "material":
        print(json.dumps(material(d), indent=2))
        s.event(d, "inspect", tier=d["trust"]["tier"])
    s.store(file, d)
    return 0
