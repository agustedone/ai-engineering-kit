#!/usr/bin/env python3
"""Personal engineering workflow. No external Python packages."""
import argparse
from pathlib import Path
import os
import shutil
import subprocess
import sys
from engine import state, workflow, lab, package, compare, commands as advanced


def parser():
    p = argparse.ArgumentParser(description="AI Engineering Kit · local, con aprobación humana")
    p.add_argument("--version", action="version", version="0.3.0")
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("pilot", help="práctica interactiva de verificación sin red ni modelos")
    validate = commands.add_parser("validate", help="suite y diagnóstico local sin inferencia")
    validate.add_argument("--clients", action="store_true", help="consultar --help y --version de clientes instalados")
    validate.add_argument("--image", help="imagen Python local autorizada para cuatro pruebas Docker")
    commands.add_parser("doctor", help="mostrar requisitos y clientes disponibles")
    new = commands.add_parser("new", help="registrar una tarea aislada o apuntar a una raíz Git")
    new.add_argument("id")
    new.add_argument("mode", choices=state.MODES)
    new.add_argument("objective", help="objetivo sin secretos, o - para leer de stdin")
    new.add_argument("--policy", type=Path, help="política externa versionada opcional")
    new.add_argument("--repo", type=Path, help="directorio Git existente y de confianza")
    for action, desc in (("plan", "presentar el diseño o el análisis, invalida la aprobación previa"),
                         ("design", "registrar el diseño de un archivo o stdin"),
                         ("approve", "leer y confirmar en la terminal"),
                         ("revoke", "anular el permiso pendiente"),
                         ("status", "mostrar estado e historial sin el contenido de la tarea"),
                         ("build", "consumir una aprobación y entregar el prompt de implementación"),
                         ("review", "revisar sin modificar el proyecto")):
        op = commands.add_parser(action, help=desc)
        op.add_argument("id")
        if action in ("plan", "build", "review", "design"):
            op.add_argument("--model", help="modelo explícito del cliente")
            op.add_argument("--agent", choices=("codex", "claude"),
                            help="abrir cliente interactivo en vez de imprimir")
        if action == "plan":
            op.add_argument("--memory", action="append", default=[])
            op.add_argument("--graph", action="store_true")
            op.add_argument("--attach", action="store_true")
        if action == "design":
            op.add_argument("--contract", type=Path, required=True)
            op.add_argument("--direct", action="store_true", help="permitir edición directa sin mediación")
            op.add_argument("--decision", type=Path, help="análisis de arquitectura vinculado al diseño")
            op.add_argument("file", type=Path, nargs="?")
    commands.add_parser("assess", help="evaluar alternativas y restricciones de arquitectura").add_argument("file", type=Path)
    advanced.extend(commands)
    commands.add_parser("demo", help="comparar reglas, muestras simuladas y control de evidencia")
    commands.add_parser("compare", help="comparar dos procesos sobre casos pareados").add_argument("file", type=Path)
    commands.add_parser("cases", help="imprimir el desafío de triage sin las respuestas")
    commands.add_parser("grade", help="evaluar JSONL desde un archivo o -").add_argument("file")
    commands.add_parser("check-package", help="comprobar perfil mínimo de skill o plugin").add_argument("directory", type=Path)
    return p


def main():
    args = parser().parse_args()
    if args.command == "validate":
        import json
        from engine import validation
        result = validation.qualify(args.clients, args.image)
        print(json.dumps(result, indent=2))
        return int(result["status"] == "FAIL")
    if args.command == "pilot":
        from engine import pilot
        return pilot.run()
    if args.command in ("register", "power"):
        import json
        from engine import experiment
        if args.command == "power":
            print(json.dumps({"planned_power": experiment.power(args.pairs, args.discordance, args.effect),
                              "pairs": args.pairs, "alpha": 0.05}))
            return 0
        result = experiment.register(args.file)
        print(json.dumps(result, indent=2))
        return int(result.get("target_met") is False)
    if args.command == "assess":
        import json
        from engine import architecture
        result = architecture.assess(architecture.read(args.file))
        print(json.dumps(result, indent=2))
        return int(result["status"] != "PASS")
    if args.command == "study":
        import json
        from engine import study
        with args.file.open(encoding="utf-8") as stream:
            report = study.analyze(stream, args.protocol, args.registration)
            print(json.dumps(report, indent=2))
        return int(report.get("protocol", {}).get("decision") == "STOP")
    if args.command == "doctor":
        print("Python", sys.version.split()[0], "· estado", state.home())
        for executable in ("git", "codex", "claude", "docker"):
            print(executable, shutil.which(executable) or "ausente")
        for mode in state.MODES:
            state.policy(mode)
        return int(not shutil.which("git") or sys.version_info < (3, 10))
    if args.command == "new":
        objective = sys.stdin.read(6001) if args.objective == "-" else args.objective
        state.init(args.id, args.mode, objective, args.repo, args.policy)
    elif args.command == "compare":
        compare.report(args.file)
    elif args.command == "check-package":
        print(package.check(args.directory))
    elif args.command in ("demo", "cases", "grade"):
        return lab.run(args)
    else:
        return workflow.run(args)
    return 0


if __name__ == "__main__":
    os.umask(0o077)
    try:
        sys.exit(main())
    except (ValueError, KeyError, RecursionError, OSError, EOFError, subprocess.TimeoutExpired) as exc:
        print("Bloqueado —", exc, file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        sys.exit(130)
