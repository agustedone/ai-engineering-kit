"""Evidence lifecycle. A launch, a successful check and human review are distinct."""
import json
import platform
import time
from . import state as s, contracts, policy, staging, control
from .contracts import require

ACTIONS = {"submit", "inspect", "export", "panel", "verify", "pack", "diagnose", "audit", "repair", "consult", "resolve", "signoff", "brief"}


def active(d):
    report = d.get("report")
    require(d["phase"] == "consumed" and report and report["approval"] == d["fingerprint"],
            "Falta una verificación de esta revisión.")
    require(report["candidate"] == contracts.candidate(d)[0], "Evidencia vencida. Ejecutá verify otra vez.")
    if d["delivery"] == "staged":
        require(d["submitted"] and d["ticket"] == d["staged"]["ticket"]
                and report["effective"] == s.digest(d["staged"]["files"]), "Entrega diferente.")
    return report


def inspect_candidate(d, file):
    report = active(d)
    view = staging.inspection(d, report)
    print(json.dumps(view, indent=2), flush=True)
    active(d)
    d["inspected"] = s.digest(report)
    s.event(d, "inspect", report=d["inspected"], view=s.digest(view))
    s.store(file, d)
    return 0


def receipt(d):
    return s.digest([d["report"], d.get("panel"), d["inspected"]])


def export(d, file):
    r = active(d)
    require(control.allowed(control.statuses(d), control.panel_status(d),
                            current=r["status"] == "PASS", staged=d["delivery"] == "staged",
                            inspected=d["inspected"] == s.digest(r), signed=d.get("signoff") == receipt(d)),
            "La exportación requiere entrega mediada, controles, inspección y firma vigentes.")
    payload = {"task": d["id"], "revision": d["revision"], "base": d["base"], "report": s.digest(r),
               "candidate": r["candidate"], "approval": d["signoff"], "effective": r["effective"],
               "files": d["staged"]["files"]}
    output = json.dumps(payload, sort_keys=True)
    s.event(d, "export-authorized", payload=s.digest(payload))
    s.store(file, d)
    active(d)
    try:
        print(output, flush=True)
    except (OSError, KeyboardInterrupt):
        s.event(d, "export-stream-failed", payload=s.digest(payload))
        s.store(file, d)
        raise
    s.event(d, "export-stream-flushed", payload=s.digest(payload))
    s.store(file, d)
    return 0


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
    outcome = "UNVERIFIED"
    if d["phase"] == "consumed" and d.get("report"):
        try:
            active(d)
            outcome = control.state(d)
        except (ValueError, OSError):
            outcome = "STALE"
    remaining = d.get("limits", {}).get("verifications", 0) - d.get("verifications", 0)
    repairs = policy.budget(d) - d.get("repairs", 0)
    phase = d["phase"]
    step = "REPLAN"
    if phase == "new":
        step = "PLAN"
    elif phase in ("planned", "approved", "designed") and "delivery" in d:
        try:
            s.current(d)
            if d.get("pending"):
                step = "RESOLVE"
            elif d["mode"] in s.READ_ONLY:
                step = "ANALYSIS_ONLY"
            elif phase == "approved":
                step = "BUILD" if d["expires"] > time.time() else "APPROVE"
            else:
                step = "DESIGN" if phase == "planned" else "APPROVE"
        except (ValueError, OSError):
            outcome = "STALE"
    elif phase == "consumed" and d.get("emitted") and d.get("delivery"):
        if outcome == "UNVERIFIED":
            if d["delivery"] == "staged" and not d.get("submitted"):
                if d["expires"] > time.time():
                    step = "SUBMIT"
            elif remaining > 0:
                step = "VERIFY"
            try:
                if step == "SUBMIT":
                    s.current(d)
                else:
                    contracts.candidate(d)
            except (ValueError, OSError):
                outcome, step = "STALE", "REPLAN"
        elif outcome == "INCONCLUSIVE" and remaining > 0:
            step = "RESTORE_THEN_VERIFY"
        elif outcome in ("REPAIR", "REVIEW_DISAGREEMENT") and repairs > 0:
            step = "REPAIR"
        elif outcome == "WAIT_FOR_REVIEW":
            step = "PANEL"
        elif outcome == "READY":
            if d["inspected"] != s.digest(d["report"]):
                step = "INSPECT"
            elif d.get("signoff") != receipt(d):
                step = "SIGNOFF"
            else:
                step = "EXPORT" if d["delivery"] == "staged" else "PACK"
    return {"next": step, "remaining_verifications": remaining, "disposition": outcome, "first_observed": incidents[0] if incidents else None, "incidents": incidents,
            "hypothesis_only": True, "remaining_repairs": policy.budget(d) - d.get("repairs", 0),
            "pending_consultation": d.get("pending")}


def pack(d):
    r = active(d)
    ok = r["status"] == "PASS"
    if d.get("panel"):
        ok = ok and d["panel"]["status"] == "PASS"
    ok = ok and control.state(d) == "READY"
    signed = ok and d.get("signoff") == receipt(d)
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
    view = {"delivery": d["delivery"], "decision": d.get("decision"), "limits": d["limits"],
            "verifications": d["verifications"], "inspection_recorded": d["inspected"] == s.digest(r),
            "disposition": control.state(d), "effective": r.get("effective"), "raw": r.get("raw"),
            "transformations": r.get("transformations"), "files": r["changed"], "checks": r["checks"], "environment": r["environment"],
            "policy_digest": s.digest(d.get("governance")),
            "client": d["profile"]["agent"], "requested_model": d["profile"]["model"],
            "panel": d.get("panel"), "known_repairs": d["repairs"], "human_resolutions": len(d["resolutions"])}
    if d.get("decision"):
        from .architecture import assess
        view["architecture_assessment"] = assess(d["decision"], d["contract"])
    print("```json\n" + json.dumps(view, indent=2).replace("`", "\\u0060") + "\n```")


def execute(args, file, d):
    action = args.command
    if action == "submit":
        result = staging.submit(d, args.file)
        s.store(file, d)
        print(json.dumps(result, indent=2))
    elif action == "inspect":
        return inspect_candidate(d, file)
    elif action == "export":
        return export(d, file)
    elif action == "audit":
        print(json.dumps({"head": s.audit(d), "events": d["history"]}, indent=2))
    elif action == "diagnose":
        print(json.dumps(diagnose(d), indent=2))
    elif action == "brief":
        fields = ("id", "mode", "base", "objective", "design", "profile", "contract", "resolutions",
                  "governance", "delivery", "decision", "limits", "pending", "revision", "fingerprint", "phase")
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
        require(d.get("delivery") == "direct" or d.get("submitted"), "Primero ejecutá submit.")
        require(d["verifications"] < d["limits"]["verifications"], "Presupuesto de verificación agotado.")
        require(not d.get("panel") or control.panel_status(d) != "FAIL", "Resolvé el rechazo con repair.")
        if d["delivery"] == "staged":
            contracts.candidate(d)
        d.update(report=None, signoff=None, inspected=None, panel=None, verifications=d["verifications"]+1)
        s.event(d, "verify:start")
        s.store(file, d)
        report = contracts.evaluate(d)
        report.update(run=len(d["history"]), approval=d["fingerprint"], environment={"os": platform.system(),
                      "python": platform.python_version(), "machine": platform.machine()})
        if d["delivery"] == "staged":
            block = d["staged"]
            report.update(raw=s.digest(block["raw"]), effective=s.digest(block["files"]),
                          transformations=block["changes"])
        d["report"] = report
        if d.get("panel_required"):
            d["panel"] = {"status": "PENDING", "evidence": s.digest(report)}
        s.event(d, "verify:end", result=report)
        s.store(file, d)
        print(json.dumps(report, indent=2))
        return int(report["status"] != "PASS")
    elif action == "repair":
        report = active(d)
        outcome = control.state(d)
        require(outcome in ("REPAIR", "REVIEW_DISAGREEMENT") and d["repairs"] < policy.budget(d),
                f"Reparación no habilitada o presupuesto agotado ({outcome}).")
        require(report["checks"][0]["status"] == "PASS", "Reconciliá el alcance antes de reparar.")
        reason = s.safe_text(args.text, 2000)
        require(reason not in [e.get("hypothesis") for e in d["history"]], "Se necesita una hipótesis nueva.")
        d.update(repair=report["candidate"], repairs=d["repairs"]+1, revision=d["revision"]+1,
                 phase="designed", grant=None, emitted=False, signoff=None)
        d["resolutions"].append({"repair": reason, "disposition": outcome, "checks": [r["id"] for r in report["checks"]
                                                              if r["status"] != "PASS"]})
        d["fingerprint"] = s.identity(d)
        s.event(d, "repair", hypothesis=reason)
        s.store(file, d)
        print("Candidato fijado. Se requiere approve y luego build.")
    elif action == "panel":
        from .study import panel
        require(not d.get("panel") or control.panel_status(d) != "FAIL", "Resolvé el rechazo con repair.")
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
        require(control.state(d) == "READY", "Revisión pendiente.")
        require(d["inspected"] == s.digest(r), "Primero ejecutá inspect sobre este informe.")
        pack(d)
        s.confirm("REVISADO", receipt(d))
        active(d)
        d["signoff"] = receipt(d)
        s.event(d, "signoff", report=d["signoff"])
        s.store(file, d)
        print("Revisión humana registrada. Sin cambios en Git.")
    return 0
