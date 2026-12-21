"""Disposable rehearsal of the user-facing protocol through the same CLI entry points."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from .state import ROOT


def run():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Abrí pilot en una terminal interactiva para revisar el diseño.")
    with tempfile.TemporaryDirectory(prefix="aek-practice-") as tmp:
        env = dict(os.environ, AEK_HOME=str(Path(tmp).resolve() / "state"))

        def step(action, *args, visible=False, expected=0):
            r = subprocess.run([sys.executable, str(ROOT / "eng.py"), action, "practice", *args],
                               cwd=tmp, env=env, text=True,
                               stdout=None if visible else subprocess.PIPE,
                               stderr=None if visible else subprocess.PIPE)
            if r.returncode != expected:
                raise ValueError(f"Se detuvo {action}. " + (r.stderr or "Revisá el mensaje de la terminal."))
            return r.stdout

        print("Ejercicio descartable. Sin modelo, sin red. Se borrará el entorno temporal al salir.", flush=True)
        step("new", "security-ai", "Validar un informe ficticio de triage y detectar evidencia vencida.")
        step("plan")
        example = ROOT / "examples/pilot"
        step("design", example / "design.md", "--contract", example / "contract.json")
        step("build", expected=2)
        print("1. La emisión sin aprobación quedó bloqueada.", flush=True)
        step("approve", visible=True)
        step("build")
        step("build", expected=2)
        print("2. La segunda emisión quedó bloqueada.")
        repo = Path(json.loads(step("status"))["repo"])
        target = repo / "decisions.jsonl"
        predicted = (ROOT / "lab/simulated.jsonl").read_bytes()
        target.write_bytes(predicted)
        report = json.loads(step("verify"))
        print("3. Contrato del fixture", report["status"], "·", report["candidate"])
        print(step("pack"))
        rows = [json.loads(line) for line in predicted.splitlines()]
        target.write_text("\n".join(json.dumps({"id": r["id"], "route": "REVIEW"}) for r in rows))
        step("pack", expected=2)
        print("4. Cambió el candidato. La evidencia anterior quedó bloqueada.")
        hold = json.loads(step("verify", expected=1))
        print("5. Derivar todo produjo", hold["status"], "· revisiones",
              hold["checks"][1]["detail"]["review"])
        step("signoff", expected=2)
        print("6. El kit impidió cerrar un resultado HOLD. Fin de la práctica.")
        return 0
