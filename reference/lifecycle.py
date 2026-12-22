"""Independent transition oracle for staged CLI traces with a mandatory panel.

Each call returns the expected process exit code. No dependencies on the implementation.
"""
from dataclasses import dataclass


@dataclass
class Model:
    phase: str = "designed"
    revision: int = 2
    valid: bool = True
    expired: bool = False
    submitted: bool = False
    checks: int = 0
    repairs: int = 0
    report: str = ""
    panel: str = ""
    inspected: bool = False
    signed: bool = False

    def step(self, action):
        if action == "revoke":
            self.phase = "revoked"
            return 0
        if action == "expire":
            self.expired = True
            return 0
        if action in ("drift", "policy", "retire"):
            self.valid = False
            return 0
        if not self.valid or self.phase == "revoked":
            return 2
        if action == "approve" and self.phase == "designed":
            self.phase, self.expired = "approved", False
            return 0
        if action == "build" and self.phase == "approved" and not self.expired:
            self.phase, self.submitted, self.checks = "consumed", False, 0
            self.report = self.panel = ""
            self.inspected = self.signed = False
            return 0
        if self.phase != "consumed":
            return 2
        if action == "submit" and not self.submitted and not self.expired:
            self.submitted = True
            return 0
        if not self.submitted:
            return 2
        if action in ("verify", "fail", "interrupt", "mixed"):
            if self.checks == 2 or self.panel == "FAIL":
                return 2
            self.checks += 1
            self.signed = self.inspected = False
            self.panel = ""
            self.report = {"verify":"PASS", "fail":"FAIL", "mixed":"UNKNOWN", "interrupt":""}[action]
            if action == "interrupt":
                return 2
            self.panel = "PENDING"
            return int(action != "verify")
        if not self.report:
            return 2
        if action == "inspect":
            self.inspected = True
            return 0
        if action == "repair" and self.repairs < 1 and (self.report == "FAIL" or self.panel == "FAIL"):
            self.repairs += 1
            self.revision += 1
            self.phase, self.signed = "designed", False
            return 0
        if self.report != "PASS" or self.panel == "FAIL":
            return 2
        if action in ("accept", "reject", "unknown"):
            self.panel = {"accept":"PASS", "reject":"FAIL", "unknown":"UNKNOWN"}[action]
            self.signed = False
            return int(action != "accept")
        if self.panel == "PASS" and self.inspected:
            if action == "signoff":
                self.signed = True
                return 0
            if action == "export" and self.signed:
                return 0
        return 2
