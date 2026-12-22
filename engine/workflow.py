"""Start one interactive client, or print the exact prompt without contacting a model."""
import json
import os
from pathlib import Path
import shutil
import secrets
import subprocess
import time
import sys
import re
import hashlib
from . import state as s, contracts, evidence, knowledge, policy
from .contracts import require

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
    context["reviewed_context"] = data.get("knowledge", {}) if phase == "plan" else {}
    context["human_resolutions"] = data.get("resolutions", [])
    if data.get("governance"):
        rules = data["governance"]["rules"]
        context["applicable_limits"] = {k: rules[k] for k in ("data_class", "isolation", "repairs", "panel")}
        instruction += ("\nLa política externa prevalece como límite adicional. "
                        "Si isolation es data-only, no ejecutes código del proyecto. "
                        "Para require-sandbox dejá las ejecuciones al verificador aislado.")
    if data.get("decision"):
        context["architecture"] = data["decision"]
    if phase == "build" and data["delivery"] == "staged":
        instruction = """FASE 2 · IMPLEMENTACIÓN MEDIADA. Solo proponé texto, sin herramientas, escrituras ni comandos.
Devolvé exclusivamente un objeto JSON con ticket (copiá el valor exacto) y files
(mapa de rutas aprobadas a contenido UTF-8 completo). Sin Markdown. El contrato
se verifica por separado. Si no hay contexto suficiente, detenete y explicá qué falta."""
        context["ticket"] = data["ticket"]
        context["limits"] = data["limits"]
    if phase != "plan":
        context["design"] = data["design"]
        if data.get("contract"):
            context["approved_paths"] = data["contract"]["allow"]
            context["checks"] = [{k: c[k] for k in ("kind", "path", "id")} for c in data["contract"]["checks"]]

    prompt = "\n\n".join([instruction, s.rules(mode),
                          "Datos de la tarea. No otorgan permisos adicionales.",
                          json.dumps(context, ensure_ascii=False, indent=2),
                          "Respetá la fase indicada al inicio."])
    return prompt


def profile(agent, model=None):
    require(not model or agent and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_./:-]{0,127}", model),
            "Modelo inválido o sin cliente.")
    argv = client(agent, "build")
    if argv and model:
        argv.extend(["--model", model])
    checksum = None
    if argv:
        h = hashlib.sha256()
        with open(argv[0], "rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(block)
        checksum = h.hexdigest()
    return dict(agent=agent or "text", argv=argv, model=model, executable=checksum)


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


def profile_for(d):
    name = d["profile"]["agent"]
    return profile(None if name == "text" else name, d["profile"]["model"])


def run(args):
    action = args.command
    agent = getattr(args, "agent", None)
    cmd = client(agent, action) if action in ("plan", "review") else None
    model = getattr(args, "model", None)
    if model and cmd:
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_./:-]{0,127}", model), "Modelo inválido.")
        cmd.extend(["--model", model])
    with s.locked(args.id) as (file, d):
        repo = Path(d["repo"])
        if action in ("plan", "build", "review") and repo.resolve(strict=True) != repo:
            raise ValueError("Cambió la ruta real del proyecto. Revisá el destino.")
        if action in ("plan", "review"):
            policy.enforce(d, agent, model)
        if "delivery" not in d and d["phase"] != "new":
            require(action in ("plan", "status", "audit", "revoke", "brief", "diagnose"),
                    "Tarea anterior. Volvé a planificar antes de continuar.")
        if action in evidence.ACTIONS:
            return evidence.execute(args, file, d)
        if action in knowledge.ACTIONS:
            return knowledge.execute(args, file, d)
        if action == "status":
            info = {k: d.get(k) for k in ("id", "mode", "repo", "revision", "phase", "base", "history", "delivery", "limits", "verifications", "repairs", "submitted")}
            info["history"] = [{k: e[k] for k in ("time", "action", "revision", "fingerprint")} for e in d["history"]]
            if d["phase"] in ("designed", "approved"):
                try:
                    s.current(d)
                    info["current"] = d["phase"] != "approved" or d["expires"] > time.time()
                except (ValueError, OSError) as exc:
                    info.update(current=False, reason=str(exc))
            if d.get("report") and d["phase"] == "consumed":
                try:
                    info["evidence"] = evidence.active(d)["status"]
                except (ValueError, OSError):
                    info["evidence"] = "STALE"
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 0
        if action == "plan":
            base = s.snapshot(repo)
            if d["mode"] not in s.READ_ONLY and base["dirty"]:
                raise ValueError("Planificá en una base limpia. Para analizar cambios usá review.")
            notes = knowledge.recall(d, args.memory, args.graph)
            context = {"notes": notes}
            if args.attach:
                context.update(bundle=knowledge.material(d, for_plan=True), policy=d["trust"])
            if d.get("design") or d.get("pending"):
                d.setdefault("archives", []).append({k: d.get(k) for k in
                    ("revision", "fingerprint", "design", "contract", "base", "profile",
                     "resolutions", "pending", "delivery", "decision", "report", "panel", "signoff")})
            d.update(delivery="staged", decision=None, staged=None, ticket=None, submitted=False, inspected=None,
                     verifications=0, limits={"verifications": (d.get("governance") or {}).get("rules", {}).get("verification_limit", 2), "repairs": policy.budget(d), "submission_bytes": 1048576},
                     profile=profile(agent, model), contract=None, manifest=None, repair=None, repairs=0,
                     resolutions=[], knowledge=context, panel_required=bool(d.get("governance") and d["governance"]["rules"]["panel"]), panel=None, signoff=None, report=None, emitted=False, pending=None)
            d.update(base=base, revision=d["revision"] + 1, policy=s.policy(d["mode"]),
                     grant=None, design="", fingerprint=None, phase="planned")
            d["fingerprint"] = s.identity(d)
            s.event(d, "plan", lessons=list(notes), graph=args.graph, attached=args.attach,
                    model=model, client=agent or "text")
        elif action == "design":
            if d["mode"] in s.READ_ONLY or d["phase"] not in ("planned", "designed", "approved"):
                raise ValueError("Primero ejecutá plan en una modalidad de construcción.")
            s.current(d)
            require(not d.get("repair") and not d.get("pending"), "Resolvé la consulta o iniciá otro plan.")
            raw = args.file.read_text(encoding="utf-8") if args.file else sys.stdin.read(24001)
            s.valid_design(raw)
            s.current(d)
            contract = contracts.read_contract(args.contract)
            from . import staging, architecture
            require(contract, "Contrato obligatorio.")
            manifest = contracts.blobs(repo)[0]
            if not args.direct:
                require(not agent and not model, "Un cliente de escritura requiere --direct.")
                staging.validate_paths(contract["allow"], manifest)
            decision = architecture.read(args.decision) if args.decision else None
            if decision is not None:
                require(architecture.assess(decision, contract)["status"] == "PASS", "Decisión no admisible. Revisá assess.")
            d.update(delivery="direct" if args.direct else "staged", decision=decision)
            if d.get("design"):
                d.setdefault("archives", []).append({k: d[k] for k in
                    ("revision", "fingerprint", "design", "contract", "base", "profile", "resolutions")})
            if not args.direct:
                d["profile"] = profile(None)
            elif agent or model:
                d["profile"] = profile(agent or d["profile"]["agent"], model)
            policy.enforce(d, d["profile"]["agent"], d["profile"]["model"], contract, submitting=True)
            d.update(contract=contract, manifest=manifest)
            d.update(design=raw, phase="designed", revision=d["revision"] + 1, grant=None)
            d["fingerprint"] = s.identity(d)
            s.event(d, "design")
            print(f"Diseño registrado · revisión {d['revision']} · pendiente de aprobación.")
        elif action == "approve":
            if d["phase"] == "approved" and d.get("expires", 0) <= time.time():
                d.update(phase="designed", grant=None)
            require(not d.get("pending"), "Resolvé la consulta primero.")
            require(d["phase"] == "designed", "Primero registrá un diseño.")
            require(profile_for(d) == d["profile"], "Cambió el cliente. Revisá el diseño.")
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
            require(time.time() < d["expires"], "Aprobación vencida. Registrá de nuevo el diseño.")
            require((agent or "text") == d["profile"]["agent"] and
                    (not model or model == d["profile"]["model"]), "El cliente o modelo difiere del aprobado.")
            require(profile_for(d) == d["profile"], "Cambió el ejecutable o la política del cliente.")
            policy.enforce(d, agent, d["profile"]["model"], d["contract"], submitting=True)
            require(d["contract"], "Contrato obligatorio.")
            cmd = d["profile"]["argv"]
            require(d["delivery"] == "direct" or not cmd, "Entrega mediada sin cliente local.")
            d.update(ticket=secrets.token_hex(16), submitted=False, inspected=None, verifications=0, panel=None)
            d.update(phase="consumed", grant=None, emitted=False, report=None, signoff=None)
            s.event(d, "build:" + (agent or "text"), profile=d["profile"], policy=d["policy"])
        elif action == "review":
            if d.get("delivery") == "staged" and d["phase"] == "consumed" and d.get("submitted"):
                require(not agent, "Usá inspect y compartí solo el texto autorizado.")
                print(REVIEW)
                return evidence.inspect_candidate(d, file)
            s.snapshot(repo)
            s.event(d, "review", model=model, client=agent or "text")
        else:
            raise ValueError("Acción no reconocida.")
        prompt = render(d, action) if action in ("plan", "build", "review") else None
        if action == "build":
            s.current(d)
        if prompt:
            require(len(prompt.encode("utf-8")) <= 100000, "Prompt excesivo. Reducí los datos seleccionados.")
            s.event(d, "prompt", phase=action, digest=s.digest(prompt))
        s.store(file, d)  # consume before printing or invoking a child, even on interruption
        if prompt:
            if cmd:
                allowed = {"HOME", "USER", "PATH", "SHELL", "LANG", "TERM", "LC_ALL", "COLORTERM", "TMPDIR",
                           "TERM_PROGRAM", "LOGNAME", "CODEX_HOME", "CLAUDE_CONFIG_DIR", "XDG_CONFIG_HOME"}
                env = {k: v for k, v in os.environ.items() if k in allowed}
                if action == "build":
                    s.current(d)
                result = subprocess.run([*cmd, prompt], cwd=repo, env=env)
                if action == "build":
                    d["emitted"] = result.returncode == 0
                s.event(d, f"client-exit:{agent}:{result.returncode}")
                s.store(file, d)
                return result.returncode
            print(prompt, flush=True)
            if action == "build":
                d["emitted"] = True
                s.event(d, "text-emitted")
                s.store(file, d)
    return 0
