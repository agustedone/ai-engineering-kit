"""Local qualification with public, fixed probes. Never open an authenticated model session."""
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from . import sandbox, state, contracts


def client_flags(name):
    path = shutil.which(name)
    if not path or not os.path.isabs(path):
        return {"status": "UNVERIFIED", "reason": "unavailable"}
    tokens = {"codex": ("--sandbox", "read-only", "workspace-write", "--ask-for-approval",
                        "on-request", "never", "--model"),
              "claude": ("--permission-mode", "plan", "default", "--model")}[name]
    with tempfile.TemporaryDirectory() as tmp:
        env = {"HOME": tmp, "PATH": os.environ.get("PATH", os.defpath), "NO_COLOR": "1",
               "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
        try:
            def call(flag):
                return subprocess.run([path, flag], cwd=tmp, env=env, capture_output=True,
                                      text=True, timeout=15, check=True).stdout
            version = call("--version").strip().splitlines()[0][:120]
            help_text = call("--help")
        except (OSError, subprocess.SubprocessError, IndexError, UnicodeError):
            return {"status": "UNVERIFIED", "reason": "could not inspect flags"}
        missing = [token for token in tokens if token not in help_text]
        return {"status": "FAIL" if missing else "PASS", "version": version, "missing": missing}


def probes(image):
    if not image:
        return {"status": "UNVERIFIED", "reason": "no pinned image selected"}
    contracts.require(sandbox.IMAGE.fullmatch(image), "Indicá una imagen Python local autorizada por digest.")
    results = {}
    for key, code, expected in (
        ("positive", b"print(42)", True),
        ("wrong", b"print(0)", False),
        ("limit", b"print('x'*70000)", "output limit"),
        ("timeout", b"import time\ntime.sleep(30)", "sandbox timeout"),
    ):
        c = dict(kind="sandbox-json", path="probe.py", input={}, image=image, expected=42)
        try:
            observed = contracts.check(c, {"probe.py":code})[0]
        except sandbox.Unavailable as exc:
            observed = str(exc)
        results[key] = {"status": "PASS" if expected == observed else "FAIL", "observed": observed}
        if key == "positive" and observed is not True:
            break
    ok = len(results) == 4 and all(r["status"] == "PASS" for r in results.values())
    return {"status":"PASS" if ok else "FAIL", "probes":results}


def qualify(clients=False, image=None):
    from reference.check_release import compare
    started = time.monotonic()
    result = {"os":platform.system(), "machine":platform.machine(), "python":platform.python_version(),
              "engine":state.policy("implement"), "guard":compare()}
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "AEK_HOME":str(Path(tmp)/"test-state"), "PYTHONDONTWRITEBYTECODE":"1"}
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]
        proc = subprocess.run(cmd, cwd=state.ROOT, env=env, capture_output=True, timeout=900, text=True)
    lines = proc.stderr.splitlines()
    count = sum(line.endswith(" ... ok") for line in lines)
    result["suite"] = {"status":"PASS" if proc.returncode == 0 and count and "OK" in lines else "FAIL",
                       "passed": count}
    result["docker"] = probes(image)
    for client in ("codex", "claude"):
        result[client+"_flags"] = client_flags(client) if clients else {"status":"UNVERIFIED"}
    result["seconds"] = round(time.monotonic()-started, 2)
    result["macos_suite"] = result["suite"]["status"] if platform.system() == "Darwin" else "UNVERIFIED"
    result["live_sessions"] = "UNVERIFIED"
    result["field_effectiveness"] = "UNVERIFIED"
    result["status"] = "FAIL" if any(isinstance(r,dict) and r.get("status") == "FAIL"
                                      for r in result.values()) else "LOCAL_CHECKS_PASS"
    return result
