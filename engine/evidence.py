"""Evidence lifecycle. A launch, a successful check and human review are distinct."""
import json
import platform
from . import state as s, contracts, policy
from .contracts import require

ACTIONS = {"panel", "verify", "pack", "diagnose", "audit", "repair", "consult", "resolve", "signoff", "brief"}


def active(d):
    report = d.get("report")
    require(d["phase"] == "consumed" and report and report["approval"] == d["fingerprint"],
            "Falta una verificación de esta revisión.")
    require(report["candidate"] == contracts.candidate(d)[0], "Evidencia vencida. Ejecutá verify otra vez.")
    return report


def diagnose(d):
    incidents = []
    for index, e in enumerate(d["history"]):
        if e["action"] == "verify:start":
            if index+1 == len(d["history"]) or d["history"][index+1]["action"] != "verify:end":
                incidents.append((index, "INCOMPLETE", "verification interrupted or stale"))
        if e["action"] == "verify:end":
            for check in e["result"]["checks"]:
                if check["status"] != "PASS":
                    incidents.append((index, check["status"], check["id"]))
        if e["action"].startswith("client-exit:") and not e["action"].endswith(":0"):
            incidents.append((index, "CLIENT", e["action"]))
    return {"first_observed": incidents[0] if incidents else None, "incidents": incidents,
            "hypothesis_only": True, "remaining_repairs": policy.budget(d) - d.get("repairs", 0),
            "pending_consultation": d.get("pending")}


def pack(d):
    r = active(d)
    ok = r["status"] == "PASS"
    if d.get("panel"):
        ok = ok and d["panel"]["status"] == "PASS"
    signed = ok and d.get("signoff") == s.digest(r)
    decision = "HUMAN REVIEW RECORDED" if signed else "AWAITING HUMAN REVIEW" if ok else "HOLD"
    print(f"# Merge-readiness evidence · {d['id']}\n\n**{decision}** · Contract {r['status']}\n")
    print(f"Revision {d['revision']} · Base `{d['base']['commit']}` · Checked {r['time']}\n")
    print(f"Candidate `{r['candidate']}`\n\nApproval `{r['approval']}`\n")
    print(f"Contract `{s.digest(d['contract'])}`\n\nEngine and guides `{d['policy']}`\n")
    print(f"Audit head `{s.audit(d)}`\n\nEvidence digest `{s.digest(r)}`\n")
    print("| Requirement | Check | Outcome |\n|---|---|---|")
    kinds = {c["id"]: c["kind"] for c in d["contract"]["checks"]}
    for row in r["checks"]:
        print(f"| {row['id']} | {kinds.get(row['id'], 'scope')} | {row['status']} |")
    print("\n## Evidence and limitations\n")
    print("Review the exact diff, rationale, rollback and any checks outside the contract before integration.")
    print("Scope covers Git-visible files. No deployment or merge permission. Review filenames before sharing.\n")
    view = {"files": r["changed"], "checks": r["checks"], "environment": r["environment"],
            "policy_digest": s.digest(d.get("governance")),
            "client": d["profile"]["agent"], "requested_model": d["profile"]["model"],
            "panel": d.get("panel"), "known_repairs": d["repairs"], "human_resolutions": len(d["resolutions"])}
    print("```json\n" + json.dumps(view, indent=2).replace("`", "\\u0060") + "\n```")


def execute(args, file, d):
    action = args.command
    if action == "audit":
        print(json.dumps({"head": s.audit(d), "events": d["history"]}, indent=2))
    elif action == "diagnose":
        print(json.dumps(diagnose(d), indent=2))
    elif action == "brief":
        fields = ("id", "mode", "base", "objective", "design", "profile", "contract", "resolutions",
                  "governance", "pending", "revision", "fingerprint", "phase")
        print(json.dumps({k: d.get(k) for k in fields}, ensure_ascii=False, indent=2))
    elif action == "consult":
        require(d["phase"] in ("planned", "designed", "approved") and not d.get("pending"),
                "Consultá antes de la emisión y resolvé una duda por vez.")
        d.update(pending=s.safe_text(args.text, 2000), grant=None,
                 phase="designed" if d["design"] else "planned")
        s.event(d, "consult", question=d["pending"])
        s.store(file, d)
        print("Consulta pendiente. Aprobación suspendida.")
    elif action == "resolve":
        require(d.get("pending"), "No hay consulta.")
        item = {"question": d["pending"], "resolution": s.safe_text(args.text, 4000)}
        print(json.dumps(item, ensure_ascii=False, indent=2))
        s.confirm("RESOLVER", s.digest(item))
        d["resolutions"].append(item)
        d.update(pending=None, revision=d["revision"]+1, grant=None)
        d["fingerprint"] = s.identity(d)
        s.event(d, "resolve", decision=item)
        s.store(file, d)
    elif action == "verify":
        require(d["phase"] == "consumed" and d.get("contract") and d.get("emitted"),
                "Se requiere una emisión exitosa con contrato.")
        d.update(report=None, signoff=None, panel=None)
        s.event(d, "verify:start")
        s.store(file, d)
        report = contracts.evaluate(d)
        report.update(run=len(d["history"]), approval=d["fingerprint"], environment={"os": platform.system(),
                      "python": platform.python_version(), "machine": platform.machine()})
        d["report"] = report
        if d.get("panel_required"):
            d["panel"] = {"status": "PENDING", "evidence": s.digest(report)}
        s.event(d, "verify:end", result=report)
        s.store(file, d)
        print(json.dumps(report, indent=2))
        return int(report["status"] != "PASS")
    elif action == "repair":
        report = active(d)
        require(report["status"] == "HOLD" and d["repairs"] < policy.budget(d), "Reparación no habilitada o presupuesto agotado.")
        require(report["checks"][0]["status"] == "PASS", "Reconciliá el alcance antes de reparar.")
        reason = s.safe_text(args.text, 2000)
        require(reason not in [e.get("hypothesis") for e in d["history"]], "Se necesita una hipótesis nueva.")
        d.update(repair=report["candidate"], repairs=d["repairs"]+1, revision=d["revision"]+1,
                 phase="designed", grant=None, emitted=False, signoff=None)
        d["resolutions"].append({"repair": reason, "checks": [r["id"] for r in report["checks"]
                                                              if r["status"] != "PASS"]})
        d["fingerprint"] = s.identity(d)
        s.event(d, "repair", hypothesis=reason)
        s.store(file, d)
        print("Candidato fijado. Se requiere approve y luego build.")
    elif action == "panel":
        from .study import panel
        verdict = panel(d, args.reports)
        if not verdict:
            verdict = {"status": "PENDING", "evidence": s.digest(d["report"])}
        d.update(panel=verdict, signoff=None, panel_required=True)
        s.event(d, "panel", decision=verdict)
        s.store(file, d)
        if args.reports:
            print(json.dumps(verdict, indent=2))
            return int(verdict["status"] != "PASS")
    elif action == "pack":
        pack(d)
    elif action == "signoff":
        r = active(d)
        require(r["status"] == "PASS", "Hay controles pendientes o fallidos.")
        require(not d.get("panel") or d["panel"]["status"] == "PASS", "Revisión externa pendiente o negativa.")
        pack(d)
        s.confirm("REVISADO", s.digest(r))
        active(d)
        d["signoff"] = s.digest(r)
        s.event(d, "signoff", report=d["signoff"])
        s.store(file, d)
        print("Revisión humana registrada. Sin cambios en Git.")
    return 0
