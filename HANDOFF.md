# AI Engineering Kit v0.3 · estado de entrega

**La implementación local está cerrada y versionada.** La adopción en un entorno de trabajo sigue sujeta a evidencia de campo. El [relevo del corte anterior](https://github.com/agustedone/ai-engineering-kit/blob/5d6bd3a9f9928f457f01b18549da43a91dfc9614/HANDOFF.md) queda como antecedente. No repitas automáticamente los pendientes de ese documento.

## Prompt para una nueva sesión

> Leé HANDOFF.md, reference/Guia-v0.3.md y reference/Validation-v0.3.md. Conservá el trabajo previo del usuario. Primero identificá la revisión y ejecutá la validación local. Compará el informe con examples/qualification-linux.json. Informá los controles observados, fallidos y no verificados. No uses datos reales de trabajo, credenciales, llamadas pagas ni instalaciones globales. Para cualquier desarrollo nuevo, presentá el diseño con alternativas, evidencia que lo refutaría, alcance y reversión. Esperá aprobación antes de programarlo. Trabajá en español, con README y entregables de equipo en inglés. No publiques cambios sin autorización.

## Primera ejecución

Desde la raíz del kit, con Python 3.10 o superior y Git, elegí un directorio privado de estado fuera de ambos repositorios. Conservá por separado las tareas de las revisiones anteriores. Para un clon, comprobá primero `git status --short --branch` y `git log -1 --oneline`.

```bash
export AEK_HOME="$HOME/.local/share/ai-engineering-kit-v03"
python3 eng.py validate --clients
python3 eng.py pilot
```

El piloto corre en un entorno descartable. Hay dos aprobaciones de diseño y un cierre. No automatices confirmaciones reales. El resultado `HOLD` del primer candidato es intencional. El segundo tiene dos errores residuales conocidos y sirve para entender por qué el contrato no basta para decidir la adopción.

## Estado por componente

| Prioridad del corte anterior | Resultado local | Evidencia |
|---|---|---|
| P0.1 · Correspondencia | Se comparan prefijos de trazas con un modelo separado. La tabla de 1.296 casos coincide. Se detectan ocho omisiones de condiciones en la implementación. | [Modelo](reference/lifecycle.py), [tabla](reference/check_release.py), [pruebas](tests/test_lifecycle.py) |
| P0.2 · Integridad | Recepción acotada, control de colisiones locales, historial de reparaciones, migración con nueva autorización, recuperación ante interrupciones y registro de salida. | [Preparación](engine/staging.py), [estado](engine/state.py), [entrega](engine/evidence.py) |
| P0.3 · Diagnóstico | Se separan defectos, evidencia inconclusa, rechazo del panel, vigencia y presupuestos. `diagnose` orienta la próxima operación. | [Control](engine/control.py), [pruebas de entrega](tests/test_release.py) |
| P1.1 · Entorno | Calificación repetible en el equipo local. Suite y piloto aprobados en Linux. Se comprobaron las opciones declaradas por Codex. | [Informe de referencia](examples/qualification-linux.json), [verificador](engine/validation.py) |
| P1.2 · Arquitectura | Escenarios, unidades, restricciones, controles, evidencia declarada, riesgo y reversión. | [Harness](examples/plugin-harness.json), [inventario](examples/batch-inventory.json), [evaluador](engine/architecture.py) |
| P1.3 · Experimentos | Planificación de potencia, registro de protocolo y orden, análisis de pares, juez, costos y reglas de corte. | [Diseño](engine/experiment.py), [estudio](engine/study.py), [pruebas](tests/test_studies.py) |
| P2 · Memoria y operación | Comparación directa y de un salto con referencias humanas. Siguiente acción y validación unificada. | [Memoria](engine/knowledge.py), [guía](reference/Guia-v0.3.md) |

## Qué falta medir en el lugar de uso

1. Repetí la suite en macOS y registrá fallos o diferencias. Si hay una imagen Docker local autorizada y fijada por digest, ejecutá las cuatro pruebas de aislamiento del [protocolo](reference/Validation-v0.3.md).
2. Con autorización del usuario para el cliente, la cuenta y el costo, ensayá sesiones reales en un proyecto descartable y sintético. Comprobá el modelo efectivo, las herramientas disponibles y los efectos reales. El perfil directo permite acciones nativas.
3. Elegí una familia de tareas inéditas y un único cambio por ensayo. Registrá muestra, evaluador independiente, orden, costo, tiempo y criterios de parada. Medí trabajo humano, recuperación de notas y utilidad por tarea. El registro local no prueba la fecha ni la independencia del evaluador.
4. Si una comprobación falla, preservá el contraejemplo mínimo y los datos en el entorno autorizado. Corregí con un nuevo diseño aprobado y una prueba de regresión. No copies datos corporativos a este Git personal.

## Invariantes para futuras modificaciones

- La emisión es única por aprobación. El cierre humano no concede permisos de integración.
- Verificación, inspección y exportación comparten la misma entrega efectiva. La huella de `files` corresponde a `report.effective`. `candidate` identifica una instantánea más amplia.
- La ausencia de evidencia obligatoria bloquea el cierre. Un fallo del entorno no consume una reparación del candidato. Un cambio de alcance requiere un nuevo plan.
- El contenido del proyecto, las notas y las respuestas del agente son entradas sin autoridad para elevar permisos. El estado local es texto plano bajo una cuenta de confianza.
- El enfoque científico y las fuentes están en [el plan](reference/Plan-v0.3.md), [el README](README.md) y [la arquitectura de referencia](reference/Arquitectura-agentes.md). Las ideas de investigación incluidas allí no implican implementación o beneficio demostrado.

## Criterio de continuidad

La referencia Linux pasó 104 pruebas con Python 3.12.16. Si la versión local discrepa, documentá revisión, comando, entorno y causa. Hasta disponer de evidencia de campo, mantené el uso como experimento supervisado. No existe una conclusión demostrada de superioridad frente a otros flujos o frente a un swarm.
