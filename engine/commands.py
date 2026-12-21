from pathlib import Path


def extend(commands):
    commands.add_parser("study", help="medir cuatro pilares y calibración de juez").add_argument("file", type=Path)
    options = {
        "panel": "preparar o recibir dos revisiones externas del mismo candidato",
        "verify": "evaluar contrato sobre los bytes del candidato",
        "pack": "emitir evidencia vigente en inglés",
        "signoff": "registrar revisión humana de un resultado PASS",
        "brief": "consultar el encargo y sus decisiones",
        "audit": "validar y mostrar el historial encadenado",
        "diagnose": "localizar el primer fallo observado",
        "repair": "proponer otra iteración sobre el fallo",
        "consult": "abrir consulta de diseño, suspende aprobaciones",
        "resolve": "registrar resolución humana",
        "propose": "proponer una lección de alcance local al proyecto",
        "promote": "revisar y habilitar una lección",
        "recall": "recuperar lecciones explícitas",
        "forget": "retirar una lección",
        "trust": "autorizar un paquete textual concreto en esta tarea",
        "material": "ver solo el contenido autorizado del paquete",
        "untrust": "retirar confianza y revocar la tarea",
    }
    for name, help_text in options.items():
        op = commands.add_parser(name, help=help_text)
        op.add_argument("id")
        if name in ("propose", "promote", "forget"):
            op.add_argument("key")
        if name in ("repair", "consult", "resolve", "propose"):
            op.add_argument("text")
        if name == "panel":
            op.add_argument("--reports", type=Path, nargs=2)
        if name == "propose":
            op.add_argument("--kind", choices=("semantic", "procedural", "episodic"), required=True)
            op.add_argument("--test", required=True)
            op.add_argument("--link", action="append", default=[])
        if name == "promote":
            op.add_argument("--evidence", required=True)
        if name == "recall":
            op.add_argument("key", nargs="+")
            op.add_argument("--graph", action="store_true")
        if name == "trust":
            op.add_argument("directory", type=Path)
            op.add_argument("--tier", choices=("T1", "T2", "T3", "T4"), required=True)
            op.add_argument("--source", required=True)
        if name in ("trust", "promote"):
            op.add_argument("--days", type=int, choices=range(1, 91), default=7, metavar="1..90")
