"""Bounded comparison against the actual release guard. Run with python3 -m reference.check_release."""
from itertools import product
from engine.control import allowed, disposition


def compare(guard=allowed):
    n = accepted = 0
    killed = set()
    for scope, a, b, panel in product(("PASS", "FAIL", "UNKNOWN"), repeat=4):
        checks = [scope, a, b]
        if scope != "PASS":
            expected = "SCOPE"
        elif "UNKNOWN" in (a, b):
            expected = "INCONCLUSIVE"
        elif (a, b) != ("PASS", "PASS"):
            expected = "REPAIR"
        else:
            expected = {"PASS": "READY", "FAIL": "REVIEW_DISAGREEMENT",
                        "UNKNOWN": "WAIT_FOR_REVIEW"}[panel]
        if disposition(checks, panel) != expected:
            raise RuntimeError((checks, panel, expected))
        for flags in product((True, False), repeat=4):
            facts = dict(zip(("current", "staged", "inspected", "signed"), flags))
            observed = guard(checks, panel, **facts)
            predicates = dict(facts, scope=scope == "PASS", first=a == "PASS",
                              second=b == "PASS", panel=panel == "PASS")
            oracle = all(predicates.values())
            if observed != oracle:
                raise RuntimeError((checks, panel, facts, observed))
            n += 1
            accepted += int(oracle)
            for omitted in predicates:
                faulty = all(v for k, v in predicates.items() if k != omitted)
                if faulty != observed:
                    killed.add(omitted)
    if len(killed) != 8 or accepted != 1:
        raise RuntimeError("Incomplete negative controls")
    return dict(projections=n, released=accepted, mismatches=0, detected_omissions=sorted(killed))


if __name__ == "__main__":
    print(compare())
