# Clientes, paquetes y operación cotidiana

Para el flujo de verificación y las políticas vigentes, consultá [la guía v0.2](Guia-v0.2.md).

## Manejo cotidiano

Para tener un comando corto durante la sesión de terminal, ejecutá estas líneas desde la raíz del kit.

```bash
export AEK_KIT="$PWD"
aek() { python3 "$AEK_KIT/eng.py" "$@"; }
aek doctor
```

Trabajá desde otra carpeta con `aek new informe-01 review 'Revisar compatibilidad del cambio' --repo "$PWD"`. Para llevar el kit a otra máquina, cloná el Git personal si está permitido. Las tareas no se sincronizan. No migres ni mezcles contenido laboral con el equipo personal.

| Necesidad | Acción |
|---|---|
| Inspeccionar el prompt | `aek plan ID` abre una revisión nueva e imprime. Cada ejecución de plan reemplaza el diseño activo e invalida la aprobación pendiente. |
| Modificar una propuesta | `aek design ID archivo.md` reemplaza el diseño actual antes de consumirlo. Requiere volver a aprobar. Guardá revisiones importantes en almacenamiento autorizado. |
| Cancelar antes de arrancar | `aek revoke ID` anula el permiso pendiente. Para retomar, volvé a planificar. |
| Examinar una tarea | `aek status ID` muestra destino, fase, historial y vigencia cuando corresponde. La huella completa es de integridad, no una credencial. |
| Detener una sesión activa | Interrumpila en el cliente, inspeccioná el diff y reconciliá efectos. El bloqueo de tarea se mantiene durante la sesión interactiva. Revocar no deshace el trabajo iniciado. |
| Corregir después de finalizar una sesión | Revisá el cambio. Con HOLD y contrato, usá repair y renová la aprobación. Para otro ciclo independiente partí de una base limpia con un checkpoint local revisado en el proyecto o un worktree nuevo. La herramienta no decide qué guardar ni modifica el historial. |
| Retención | El historial incluye fecha UTC, operación, revisión y huella. Conserva objetivo, revisiones, consultas, propuestas y evidencia, sin transcripciones completas. No hay caducidad ni limpieza automática. Al cerrar el trabajo, aplicá la retención autorizada al JSON, workspace, historiales del cliente y copias de respaldo. No borres un workspace sin revisar su contenido. |

Si `doctor` muestra que falta un cliente, podés seguir con texto. Si faltan Python o Git, usá los canales de software autorizados de tu máquina. Los mensajes de rechazo del kit salen por stderr con estado 2. Los clientes devuelven su código de salida. Un cliente que termina con cero no demuestra que la tarea esté bien resuelta.

## Contrato de los adaptadores

| Fase | Codex CLI | Claude Code |
|---|---|---|
| Plan o revisión | `--sandbox read-only --ask-for-approval never` | `--permission-mode plan` |
| Implementación | `--sandbox workspace-write --ask-for-approval on-request` | `--permission-mode default` |

Las opciones son solicitudes al cliente. El modo de planificación de Claude Code no equivale a un aislamiento del sistema operativo. Abrí clientes confiables del PATH, comprobá sus versiones y revisá el modo visible. Si los permisos efectivos son más amplios de lo previsto, interrumpí la sesión y usá la salida de texto en un entorno restringido.

El lanzamiento usa un argumento por elemento sin shell intermedio. Elegir `--agent` envía el encargo al cliente configurado, que puede contactar al proveedor, cargar su configuración y acceder a archivos. El entorno puede contener otras credenciales. Usá un perfil aislado, sin servidores ni herramientas innecesarias. Los datos de un repo, del proveedor y del usuario pueden tener políticas distintas.

Un lock cooperativo evita dos operaciones sobre el mismo ID. Dos IDs distintos no se coordinan entre sí. El equipo controla sus worktrees, los permisos de la CLI y la aprobación de cambios. Una persona o proceso con el mismo usuario local puede alterar el programa, el estado o el prompt. El desafío interactivo evita errores cotidianos y no acredita una identidad. No uses esto como control de producción, entorno multiusuario, bóveda de secretos o sustituto de revisión de código.

## Encargos listos para probar

```bash
aek new arquitectura-01 architecture 'Diseñar snapshots versionados para un catálogo de servicios. Comparar lotes y eventos. Calcular capacidad con supuestos y proponer un experimento de falla.'
aek new harness-01 harness 'Diseñar un ejecutor local con límite de pasos. Solo herramientas simuladas. Verificar cancelación, eventos repetidos y evidencia vencida.'
aek new skill-01 skill 'Diseñar una rutina que convierta decisiones de arquitectura en un ADR en inglés con evidencia y supuestos. Nunca inventar datos o aprobar el diseño.'
aek new paquete-01 plugin 'Agrupar una rutina de revisión de ADR y otra de evaluación de evidencia en un paquete textual para ambos clientes. Sin hooks, red ni instalación.'
aek new evaluacion-01 evaluation 'Medir si resúmenes de informes sintéticos conservan estado y fuente. Incluir un caso donde corresponde abstenerse.'
```

Después elegí una tarea y ejecutá `aek plan skill-01 --agent claude` o el equivalente. No se instalan skills, plugins ni conectores por crear una tarea. Usá únicamente objetivos dentro del alcance permitido y mantené el desarrollo en la carpeta de proyecto que informa `new`.

## Perfil mínimo de paquetes

`aek check-package /ruta/al/paquete` valida un subconjunto específico para prototipos textuales. Apuntá al subdirectorio del paquete y no a un repo con metadatos Git ni a una colección de pruebas.

- Una skill consiste en una carpeta con nombre ASCII en minúsculas, dígitos y guiones simples, con un máximo de 64 caracteres. `SKILL.md` debe comenzar con cuatro líneas, en orden. La primera y la última son `---`. La segunda tiene `name: mi-rutina`, igual al directorio. La tercera es `description: "Describe cuándo usarla."` con formato de string JSON de hasta 1024 caracteres. El cuerpo debe tener instrucciones. Las referencias de texto van en `references/` con extensión `.md` o `.txt`.
- Un plugin tiene `plugin.json` con los campos `$schema`, `name`, `version` y `description`. El esquema es `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`. El archivo `.claude-plugin/plugin.json` usa los mismos tres últimos valores. La versión tiene forma x.y.z. Las rutinas compartidas residen en `skills/<nombre>/SKILL.md`.
- Se admite documentación raíz `README.md` y `LICENSE` o `LICENSE.md`. Quedan fuera del perfil extensiones de host, configuraciones activas, scripts, enlaces y otros recursos. El control estructural no valida esquema completo, semántica YAML general, seguridad del contenido ni ejecución. Un Markdown válido puede incluir instrucciones nocivas. Revisá manualmente todo el paquete.

Para Claude Code, una vez autorizado, contrastá el resultado con `claude plugin validate /ruta/al/paquete`. Para Codex, probá el paquete en el flujo local documentado por la versión instalada. Ejecutá pruebas de descubrimiento positivo y negativo en sesiones nuevas. Verificá que otro plugin con nombre parecido no tome la tarea, que se respete la negativa de permisos y que al desactivar el paquete deje de dispararse. Registrá versión y resultado por host.

Documentación externa disponible en [Codex CLI](https://developers.openai.com/codex/cli/reference/), [Claude Code CLI](https://code.claude.com/docs/en/cli-reference), [Agent Skills](https://agentskills.io/specification), [OpenAI Plugins](https://developers.openai.com/plugins/build/plugins) y [Claude Code Plugins](https://code.claude.com/docs/en/plugins/manifest-reference).

## Evidencia de los adaptadores

Se probó la CLI en Linux con Python 3.12 y Git. La suite incluye clientes simulados que registran argumentos y carpeta de trabajo. Los controles de revisión, integración de modelos reales, permisos empresariales, costos y comportamiento sobre macOS necesitan verificación en el entorno autorizado. Ejecutá los tests tras cada actualización. Al cambiar el motor o la guía aplicable, volvé a planificar las tareas pendientes.

Para una primera validación profesional, repetí el mismo encargo de bajo riesgo con y sin estas guías. Medí minutos hasta una entrega aceptable, errores detectados después de la revisión, decisiones que requirieron rehacerse y costo. Separá tareas de diseño, construcción y revisión. Conservá en el entorno aprobado un ADR y un caso de regresión por fallo relevante. Ajustá el proceso según lo observado.
