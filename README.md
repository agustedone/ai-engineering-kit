# AI Engineering Kit

Flujo personal para investigar, diseñar y desarrollar con IA desde una Mac. La conversación es en español. Los entregables para el equipo se piden en inglés. El kit se mantiene separado de los repos de trabajo. Versión 0.1.0.

## Primeros cinco minutos

Necesitás Git y Python 3.10 o superior en macOS o Linux. No hay paquetes de Python para instalar. Desde la raíz de este repo ejecutá lo siguiente.

```bash
python3 eng.py doctor
python3 eng.py demo
python3 -m unittest discover -s tests -v
```

`doctor` muestra los clientes disponibles. `demo` compara 16 casos de triage sintético y ejecuta un modelo finito de aceptación de cambios. No necesita credenciales, red ni acceso a un proyecto. Las respuestas del ejemplo son simuladas. Para probar un modelo de verdad, seguí el [piloto de seguridad](reference/Piloto-seguridad.md).

### El primer encargo

```bash
python3 eng.py new triage-01 security-ai 'Diseñar un asistente que priorice revisiones vencidas a partir de notas sintéticas, sin cerrar casos. Comparar contra las reglas actuales y medir el trabajo humano.'
python3 eng.py plan triage-01 --agent codex
```

Con Claude Code usá `--agent claude` en lugar de `--agent codex`. Sin `--agent` el programa imprime el prompt y no contacta a ningún modelo. Por ejemplo, `python3 eng.py plan triage-01 | pbcopy` lo copia en macOS. Cada `plan` inicia una revisión nueva. Elegí una vía.

1. Leé el diseño y discutí las alternativas en la sesión de planificación. Mantené el cliente en modo de lectura. No cambies a implementación dentro de esa conversación.
2. Copiá únicamente el diseño final en Markdown con los cuatro títulos de [design.md](templates/design.md). Cerrá el cliente y ejecutá los dos comandos siguientes desde tu terminal.

```bash
pbpaste | python3 eng.py design triage-01
python3 eng.py approve triage-01
```

3. El programa vuelve a mostrar la tarea, la base Git y el diseño. Si estás de acuerdo, escribí el desafío que ves. Si querés cambios, registrá otro diseño. Solo después de aprobar ejecutá lo siguiente.

```bash
python3 eng.py build triage-01 --agent codex
python3 eng.py review triage-01 --agent codex
python3 eng.py status triage-01
```

`build` emite un solo prompt de implementación o abre una sesión interactiva. Imprimirlo también consume el permiso. `review` abre una revisión de lectura sin certificar la calidad del código. Una ejecución fallida después de consumir el permiso requiere volver a planificar. El kit no hace commit, push, merge ni despliegue del proyecto.

## Checklist para cualquier tarea

- [ ] Entiendo la decisión, el usuario afectado y el costo de una equivocación.
- [ ] Tengo una línea base, una alternativa, evidencia versionada y una razón para usar o descartar IA.
- [ ] Definí el alcance, los datos permitidos, la autoridad, los contratos y los efectos prohibidos.
- [ ] Especifiqué criterios de aceptación, un caso negativo y el resultado que refutaría la propuesta.
- [ ] Aprobé el diseño de esta revisión antes de programar.
- [ ] Verifiqué el candidato final con evidencia externa al generador e identifiqué lo pendiente.
- [ ] Entregué decisión, impacto, límites, responsable y reversión en inglés cuando corresponde.

## Elegir la modalidad

| Modo | Usalo para | Resultado esperado |
|---|---|---|
| `research` | Investigar evidencia y comparar enfoques | Conclusión condicionada, fuentes y prueba que cambiaría la decisión |
| `architecture` | Diseñar sistemas escalables y contrastar alternativas | ADR, contratos, capacidad, fallos y evolución |
| `review` | Examinar un artefacto o cambios existentes | Hallazgos priorizados y cobertura faltante |
| `implement` | Corregir o construir software | Incremento pequeño con regresión y entrega |
| `security-ai` | Asistir procesos defensivos | Propuesta medible, prioridad mínima y derivación segura |
| `evaluation` | Construir evaluaciones | Oráculo, corpus, métricas y comparación controlada |
| `harness` | Crear un entorno de prueba o ejecución | Máquina de estados, límites y simulación de fallos |
| `skill` | Codificar una rutina repetible | Paquete de instrucciones y casos de activación |
| `plugin` | Agrupar capacidades para ambos clientes | Manifiestos, skills y pruebas por host |

Los tres primeros modos terminan en análisis con `plan`. Si decidís construir una arquitectura, creá una tarea de construcción con la decisión como contexto y aprobá el diseño concreto de esa implementación. El comando `review ID` adicional sirve para examinar el resultado de cualquier tarea. Las guías de cada modalidad están en [guides](guides/).

```mermaid
flowchart TD
    N["Objetivo y destino"] --> P["Plan de lectura"]
    P --> Q{"¿Requiere construir?"}
    Q -->|No| X["Informe y límites"]
    Q -->|Sí| D["Registrar diseño"]
    D --> H{"¿Aprobación humana?"}
    H -->|Revisar| D
    H -->|Sí| V{"¿Sigue vigente?"}
    V -->|No| P
    V -->|Sí| B["Consumir permiso y entregar tarea"]
    B --> R["Revisión y evidencia"]
    R -->|Cambio de alcance| P
    R -->|Cierre humano| X
```

## Repetir el flujo sin clientes

```bash
python3 eng.py new inventario-01 implement 'Evitar falsas altas tras un lote parcial. Solo prototipo en memoria.'
python3 eng.py plan inventario-01
python3 eng.py design inventario-01 examples/design-es.md
python3 eng.py approve inventario-01
python3 eng.py build inventario-01
python3 eng.py status inventario-01
```

El último `build` imprime lo que recibiría el agente. No genera el producto solo. Repetilo y comprobá que se bloquea. El [diseño en español](examples/design-es.md) muestra el tamaño de una aprobación útil. El [ADR en inglés](examples/decision-en.md) muestra la decisión de arquitectura para una evolución con persistencia. Son dos alcances distintos.

## Trabajar fuera de los repos del equipo

Por defecto `new` crea un Git vacío en `~/.local/share/ai-engineering-kit/workspaces/ID`. El estado queda en `~/.local/share/ai-engineering-kit/tasks/ID.json`. Para usar otro proyecto pasá su raíz Git explícitamente al crear la tarea. La carpeta del kit debe estar fuera del destino.

```bash
python3 eng.py new servicio-01 architecture 'Comparar procesamiento por lotes y eventos. Identificar supuestos de escala y recuperación.' --repo "$HOME/proyectos/servicio"
python3 eng.py plan servicio-01 --agent claude
```

- Para construir, usá una base Git limpia. Si ya tenés cambios, usá un worktree separado o preservalos según tu flujo habitual. No hace falta borrar, descartar ni guardar nada en este kit. El modo `review` admite un árbol con cambios.
- El kit no instala instrucciones globales, no agrega archivos de configuración al destino y no envía telemetría. La integración explícita es abrir el cliente en el proyecto con `--repo` y `--agent`. Los permisos, hooks, herramientas y registros del cliente siguen siendo los de ese entorno.
- Podés fijar `AEK_HOME` a una ruta absoluta privada fuera de ambos repos antes de crear tareas. Usá un directorio por contexto. Para actividad laboral usá únicamente almacenamiento, cuentas y modelos permitidos, aun si el proyecto de herramientas es personal. Nunca copies datos internos a este GitHub.
- Para objetivos largos, `python3 eng.py new mi-tarea research - < "$HOME/brief.md"` lee stdin. El objetivo y el diseño se guardan localmente en claro. El prompt puede quedar visible en procesos, terminal e historial del cliente. No incluyas secretos. Revisá [operación y límites](reference/Operacion.md) antes de usar información real.

## Documentación por objetivo

| Necesidad | Recurso |
|---|---|
| Entender cada decisión y sus límites | [Fundamentos y pruebas de refutación](reference/Fundamentos.md) |
| Estudiar topología, memoria, SDLC, verificación y límites teóricos | [Arquitectura de referencia](reference/Arquitectura-agentes.md) |
| Medir valor incremental de IA en seguridad | [Piloto, métricas y criterios de corte](reference/Piloto-seguridad.md) |
| Operar, revocar, retomar, evaluar paquetes y conocer riesgos | [Manual de operación](reference/Operacion.md) |
| Reutilizar el método como texto en otro entorno | [Protocolo breve](reference/Protocolo-de-ingenieria.md) |
| Redactar entregables | [ADR](templates/decision-en.md) · [Experimento](templates/experiment-en.md) · [Entrega](templates/handoff-en.md) |

**Límite central.** La CLI controla cuándo entrega un encargo de implementación. La seguridad de lo que hace el cliente depende de su configuración, aislamiento y controles de la organización. Aprobar un diseño no equivale a aprobar el código resultante ni autoriza cambios externos.
