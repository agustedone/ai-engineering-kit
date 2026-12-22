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
        predicted = (ROOT / "lab/simulated.jsonl").read_text(encoding="utf-8")
        rows = [json.loads(line) for line in predicted.splitlines()]
        deferred = "\n".join(json.dumps({"id": r["id"], "route": "REVIEW"}) for r in rows)

        def propose(body):
            step("approve", visible=True)
            step("build")
            step("build", expected=2)
            task = json.loads((Path(env["AEK_HOME"]) / "tasks/practice.json").read_text())
            delivery = Path(tmp) / "proposal.json"
            delivery.write_text(json.dumps({"ticket": task["ticket"], "files": {"decisions.jsonl": body}}))
            step("submit", delivery)
            step("submit", delivery, expected=2)
            return Path(task["repo"])

        print("2. Control negativo con derivación total. Revisá el diseño descartable.", flush=True)
        repo = propose(deferred)
        hold = json.loads(step("verify", expected=1))
        print("3.", hold["status"], "· revisiones", hold["checks"][1]["detail"]["review"], flush=True)
        step("signoff", expected=2)
        step("export", expected=2)
        step("repair", "Reemplazar la derivación indiscriminada con la muestra contextual sintética.")
        print("4. Segunda propuesta. Se requiere otra autorización.", flush=True)
        propose(predicted)
        report = json.loads(step("verify"))
        step("export", expected=2)
        print("5. Revisá las transformaciones y los dos desacuerdos residuales T08 y T13.", flush=True)
        step("inspect", visible=True)
        step("signoff", visible=True)
        payload = json.loads(step("export"))
        from .state import digest
        if digest(payload["files"]) != report["effective"] or (repo / "decisions.jsonl").exists():
            raise ValueError("Entrega inconsistente.")
        step("revoke")
        step("export", expected=2)
        print("6. Entrega verificada sin escribir en el proyecto. Revocación comprobada.")
        return 0
