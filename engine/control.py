"""Pure release decision, also exercised by the independent finite reference."""
from . import state as s


def disposition(checks, panel):
    if not checks or checks[0] != "PASS":
        return "SCOPE"
    if any(x not in ("PASS", "FAIL") for x in checks):
        return "INCONCLUSIVE"
    if "FAIL" in checks:
        return "REPAIR"
    if panel == "FAIL":
        return "REVIEW_DISAGREEMENT"
    if panel != "PASS":
        return "WAIT_FOR_REVIEW"
    return "READY"


def allowed(checks, panel, *, current, staged, inspected, signed):
    if not (current and staged and inspected and signed):
        return False
    return disposition(checks, panel) == "READY"


def panel_status(d):
    panel = d.get("panel")
    if not panel:
        return "PENDING" if d.get("panel_required") else "PASS"
    if panel["evidence"] != s.digest(d["report"]):
        return "PENDING"
    reviews = panel.get("reviews", {})
    if set(reviews) != {"correctness", "operations"}:
        return "PENDING"
    verdicts = [r["verdict"] for r in reviews.values()]
    if "FAIL" in verdicts:
        return "FAIL"
    return "PASS" if panel["status"] == "PASS" and verdicts == ["PASS", "PASS"] else "PENDING"


def statuses(d):
    report = d["report"]
    ids = ["$scope"] + [c["id"] for c in d["contract"]["checks"]]
    if ids != [r["id"] for r in report["checks"]]:
        return []
    return [r["status"] for r in report["checks"]]


def state(d):
    return disposition(statuses(d), panel_status(d))
