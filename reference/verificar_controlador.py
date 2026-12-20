"""Exploración exhaustiva de un modelo finito del control de aceptación.

Uso: python3 verificar_controlador.py  (Python 3.10+, solo biblioteca estándar).
No ejecuta código del repositorio ni invoca modelos de lenguaje. Captura una
carrera entre la emisión de un informe y la decisión de aceptar un cambio.
Los eventos son atómicos. Solo se evalúan las propiedades declaradas aquí.
"""
from collections import Counter, deque
from dataclasses import dataclass, replace
from itertools import product

GATES = ("build", "pruebas", "invariante")
RESULTS = ("PASS", "FAIL", "UNKNOWN")
MAX_TRIES = 2


@dataclass(frozen=True)
class Report:
    base: int
    patch: int
    results: tuple[str, ...]


@dataclass(frozen=True)
class State:
    head: int = 0
    base: int = 0
    patch: int = 0
    allowed: bool = True
    remaining: int = MAX_TRIES
    report: Report | None = None
    final: str = ""


def decision(s: State, mutant: str) -> str:
    """La lectura, comprobación y aceptación constituyen una transición atómica."""
    r = s.report
    if r is None:
        raise ValueError("Falta el informe")
    if not s.allowed and mutant != "omitir_permiso":
        return "BLOQUEAR"
    if s.head != r.base and mutant != "omitir_base":
        return "REVALIDAR"
    if s.patch != r.patch and mutant != "omitir_parche":
        return "REVALIDAR"
    if "FAIL" in r.results:
        return "REPARAR"
    if "UNKNOWN" in r.results and mutant != "ignorar_inconcluso":
        return "ESCALAR"
    return "ACEPTAR"


def successors(s: State, mutant: str):
    if s.final:
        return
    # El entorno puede cambiar antes o después de la verificación.
    if s.head == 0:
        yield "avanza la rama", replace(s, head=1)
    if s.patch == 0:
        yield "cambia el parche", replace(s, patch=1)
    if s.allowed:
        yield "se revoca el permiso", replace(s, allowed=False)
    if s.report is None:
        if not s.allowed or s.remaining == 0:
            yield "sin permiso o presupuesto", replace(s, final="BLOQUEAR")
            return
        for results in product(RESULTS, repeat=len(GATES)):
            report = Report(s.base, s.patch, results)
            yield "verificar " + "/".join(results), replace(
                s, report=report, remaining=s.remaining - 1
            )
        return
    action = decision(s, mutant)
    if action in ("REPARAR", "REVALIDAR") and s.remaining:
        if action == "REPARAR" and s.patch == 1:
            yield "sin otra reparación", replace(s, final="ESCALAR")
        else:
            yield action, replace(s, base=s.head, report=None,
                                  patch=1 if action == "REPARAR" else s.patch)
    else:
        if action in ("REPARAR", "REVALIDAR"):
            action = "AGOTADO"
        yield action, replace(s, final=action)


def violations(s: State) -> list[str]:
    """Propiedades del modelo, expresadas independientemente del controlador."""
    bad = []
    if not (0 <= s.remaining <= MAX_TRIES):
        bad.append("presupuesto")
    if s.final != "ACEPTAR":
        return bad
    r = s.report
    if not s.allowed:
        bad.append("permiso revocado")
    if r is None:
        return bad + ["sin informe"]
    if not (s.head == s.base == r.base):
        bad.append("base obsoleta")
    if s.patch != r.patch:
        bad.append("parche diferente")
    if r.results != ("PASS",) * len(GATES):
        bad.append("evidencia incompleta o negativa")
    return bad


def explore(mutant: str):
    start = State()
    queue = deque([(start, ())])
    seen = {start}
    outcomes = Counter()
    edges = 0
    graph = {}
    first = None
    while queue:
        s, trace = queue.popleft()
        bad = violations(s)
        if bad and first is None:
            first = (bad, trace)
        if s.final:
            outcomes[s.final] += 1
        graph[s] = set()
        for label, child in successors(s, mutant):
            graph[s].add(child)
            edges += 1
            if child not in seen:
                seen.add(child)
                queue.append((child, trace + (label,)))
        if not s.final and not graph[s]:
            raise RuntimeError("Estado no terminal sin sucesor")
    # Punto fijo universal: un estado termina si todos sus sucesores terminan.
    terminating = {s for s in seen if s.final}
    while True:
        more = {s for s in seen - terminating if graph[s] <= terminating}
        if not more:
            break
        terminating |= more
    if terminating != seen:
        raise RuntimeError("Existe un camino infinito en el modelo finito")
    return len(seen), edges, outcomes, first


def main():
    n, edges, outcomes, first = explore("referencia")
    if first or not outcomes["ACEPTAR"] or not outcomes["ESCALAR"]:
        raise RuntimeError(f"El controlador de referencia falló o es trivial: {first}")
    print(f"Referencia: {n} estados, {edges} transiciones, 0 violaciones.")
    print(f"Estados terminales distintos: {dict(outcomes)}")
    print("Todos los caminos del modelo terminan.")
    for mutant, expected in (
        ("omitir_base", "base obsoleta"),
        ("omitir_parche", "parche diferente"),
        ("omitir_permiso", "permiso revocado"),
        ("ignorar_inconcluso", "evidencia incompleta o negativa"),
    ):
        first = explore(mutant)[-1]
        if first is None or expected not in first[0]:
            raise RuntimeError(f"Control negativo no detectado: {mutant}")
        print(f"{mutant}: {' → '.join(first[1])} ({expected})")


if __name__ == "__main__":
    main()
