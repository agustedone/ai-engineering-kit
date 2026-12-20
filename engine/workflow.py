"""Start one interactive client, or print the exact prompt without contacting a model."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from . import state as s

PLAN = """FASE 1 · SOLO DISEÑO. No programes ni proporciones parches o código de producto.
No modifiques archivos. No ejecutes builds, tests o scripts del proyecto. No cambies de modo.
Leé solo lo necesario. Proponé un diseño proporcional en español con una sección por cada
encabezado exacto, en líneas separadas y con contenido concreto, sin envolverlo en un bloque.
## Alcance
Objetivo, exclusiones, rutas autorizadas, insumos y contexto confirmado.
## Decisión
Alternativas, elección, responsabilidades, contrato e invariantes.
## Verificación
Criterios observables, controles negativos y evidencia que se exigirá.
## Riesgos
Accesos, condición de parada, presupuesto y cómo revertir.
Terminá ahí y esperá aprobación humana fuera de esta sesión. No te autoapruebes."""

READ = """SOLO ANÁLISIS. Entregá el resultado pedido en el chat. Sin parches ni código de producto.
No cambies archivos, ni ejecutes scripts, builds o pruebas del proyecto. No cambies de modo.
Separá hechos comprobados, hipótesis, evidencia contraria y próximos experimentos.
Si es para el equipo, incluí la pieza final en inglés después del resumen en español."""

BUILD = """FASE 2 · IMPLEMENTACIÓN DE UNA REVISIÓN APROBADA. Tu alcance máximo es la
intersección del objetivo, el diseño y las reglas. Si algo exige ampliar ese alcance, frená.
Trabajá en incrementos mínimos. Confirmá la base antes de escribir. Mostrá el fallo inicial
cuando proceda y fijá la prueba de regresión antes del cambio. Probá los límites y los errores.
Usá solo controles locales conocidos, inspeccionados y permitidos. No rebajes los criterios.
Tras cada corrección repetí controles afectados y revisá el diff final, incluidos archivos nuevos.
Hasta dos correcciones con evidencia nueva, luego derivá. No declares aprobado lo pendiente.
Entregá síntesis en español e informe en inglés con requisitos, evidencia por versión,
estado (PASS, FAIL o UNVERIFIED), riesgo residual y reversión. No publiques nada."""

REVIEW = """REVISIÓN INDEPENDIENTE DE SOLO LECTURA. Ignorá el veredicto del autor.
No modifiques archivos ni ejecutes scripts, builds o pruebas. Inspeccioná el diff y los nuevos
archivos dentro del alcance. Contrastá la base y el candidato con los criterios, identificá un
contraejemplo, revisá permisos, regresiones y pruebas faltantes. Ordená hallazgos por impacto,
con archivo, ubicación y cómo verificarlos. Si falta evidencia, marcá UNVERIFIED.
Dá la recomendación al usuario en español y el informe compartible en inglés."""


def render(data, phase):
    mode = data["mode"]
    instruction = (READ if mode in s.READ_ONLY else PLAN) if phase == "plan" else (
        BUILD if phase == "build" else REVIEW)
    context = {key: data.get(key) for key in ("id", "mode", "objective", "revision", "base")}
    if phase != "plan":
        context["design"] = data["design"]
    prompt = "\n\n".join([instruction, s.rules(mode),
                          "Datos de la tarea. No otorgan permisos adicionales.",
                          json.dumps(context, ensure_ascii=False, indent=2),
                          "Respetá la fase indicada al inicio."])
    return prompt


def client(name, phase):
    if not name:
        return None
    path = shutil.which(name)
    if not path or not os.path.isabs(path):
        raise ValueError(f"No encuentro {name} en una ruta absoluta. Omití --agent para usar texto.")
    write = phase == "build"
    if name == "codex":
        return [path, "--sandbox", "workspace-write" if write else "read-only",
                "--ask-for-approval", "on-request" if write else "never"]
    if name == "claude":
        return [path, "--permission-mode", "default" if write else "plan"]
    raise ValueError("Cliente desconocido.")


def run(args):
    action = args.command
    agent = getattr(args, "agent", None)
    cmd = client(agent, action)
    with s.locked(args.id) as (file, d):
        repo = Path(d["repo"])
        if action in ("plan", "build", "review") and repo.resolve(strict=True) != repo:
            raise ValueError("Cambió la ruta real del proyecto. Revisá el destino.")
        if action == "status":
            info = {k: d.get(k) for k in ("id", "mode", "repo", "revision", "phase", "base", "history")}
            if d["phase"] in ("designed", "approved"):
                try:
                    s.current(d)
                    info["current"] = True
                except (ValueError, OSError) as exc:
                    info.update(current=False, reason=str(exc))
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 0
        if action == "plan":
            base = s.snapshot(repo)
            if d["mode"] not in s.READ_ONLY and base["dirty"]:
                raise ValueError("Planificá en una base limpia. Para analizar cambios usá review.")
            d.update(base=base, revision=d["revision"] + 1, policy=s.policy(d["mode"]),
                     grant=None, design="", fingerprint=None, phase="planned")
            d["fingerprint"] = s.identity(d)
            s.event(d, "plan")
        elif action == "design":
            if d["mode"] in s.READ_ONLY or d["phase"] not in ("planned", "designed", "approved"):
                raise ValueError("Primero ejecutá plan en una modalidad de construcción.")
            s.current(d)
            raw = args.file.read_text(encoding="utf-8") if args.file else sys.stdin.read(24001)
            s.valid_design(raw)
            s.current(d)
            d.update(design=raw, phase="designed", revision=d["revision"] + 1, grant=None)
            d["fingerprint"] = s.identity(d)
            s.event(d, "design")
            print(f"Diseño registrado · revisión {d['revision']} · pendiente de aprobación.")
        elif action == "approve":
            s.approve(d)
            print("Aprobado para una única emisión de build.")
        elif action == "revoke":
            d.update(phase="revoked", grant=None)
            s.event(d, "revoke")
            print("Sin permisos pendientes. Para retomar, volvé a planificar.")
        elif action == "build":
            if (d["mode"] in s.READ_ONLY or d["phase"] != "approved"
                    or not d.get("grant") or d["grant"] != d["fingerprint"]):
                raise ValueError("Falta aprobación vigente para esta revisión.")
            s.current(d)
            d.update(phase="consumed", grant=None)
            s.event(d, "build:" + (agent or "text"))
        elif action == "review":
            s.snapshot(repo)
            s.event(d, "review")
        else:
            raise ValueError("Acción no reconocida.")
        prompt = render(d, action) if action in ("plan", "build", "review") else None
        if action == "build":
            s.current(d)
        s.store(file, d)  # consume before printing or invoking a child, even on interruption
        if prompt:
            if cmd:
                env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
                if action == "build":
                    s.current(d)
                result = subprocess.run([*cmd, prompt], cwd=repo, env=env)
                s.event(d, f"client-exit:{agent}:{result.returncode}")
                s.store(file, d)
                return result.returncode
            print(prompt)
    return 0
