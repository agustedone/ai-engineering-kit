# Operación verificable de la v0.2

## Primer recorrido sin credenciales

En el directorio del kit ejecutá `python3 eng.py pilot` desde una terminal interactiva. Se crea un Git en una carpeta temporal y se usa el flujo real. Revisá el diseño y escribí el desafío únicamente para esta práctica. El kit usa respuestas sintéticas, prueba bloqueo previo, consumo único, aceptación del fixture, invalidación por cambio y rechazo de una estrategia que deriva todo. El entorno se descarta al finalizar. No instala ni invoca clientes.

Para los comandos siguientes definí una función de sesión desde la raíz del kit.

```bash
export AEK_KIT="$PWD"
aek() { python3 "$AEK_KIT/eng.py" "$@"; }
```

## Construcción supervisada

1. Creá una tarea con `aek new tarea-01 implement 'Objetivo' --repo "$HOME/proyectos/ejemplo"`. Sin `--repo` se crea un Git vacío propio. Para una restricción adicional podés agregar `--policy /ruta/privada/policy.json`. Una política no válida, caducada o modificada bloquea las operaciones dependientes.
2. Pedí un diseño con `aek plan tarea-01 --agent codex` o `--agent claude`. Usá `--model` para fijar el identificador solicitado. Con el modelo predeterminado, el proveedor puede cambiar la versión. No uses un perfil personal para enviar información laboral. Sin `--agent` el kit imprime instrucciones en español, aptas para inspección local.
3. Si falta una decisión, `aek consult tarea-01 '¿Qué pasa si la fuente está vencida?'` suspende la aprobación. `aek resolve tarea-01 'Mantener el último resultado vigente y pedir revisión'` muestra y registra la respuesta humana. Consultá `aek brief tarea-01`. Una nueva planificación reemplaza el encargo y reinicia sus resoluciones activas.
4. Guardá el diseño y el contrato fuera del repo de destino. Usá `aek design tarea-01 /ruta/design.md --contract /ruta/contract.json` o `pbpaste | aek design tarea-01 --contract /ruta/contract.json`. El contrato se incorpora por valor. Editar el original no cambia una autorización. Para cambiarlo volvé a registrarlo antes de construir. El cliente se hereda de plan. Para pasar de texto a cliente hay que elegirlo en design, antes de aprobar.
5. Ejecutá `aek approve tarea-01`. Revisá el objetivo, cliente, modelo solicitado, parámetros, archivos, comprobaciones, resoluciones y riesgos. La aprobación vale una emisión y 60 minutos. Si venció sin utilizarse, repetí approve. Para cancelar, `aek revoke tarea-01`. Evitá autorizaciones sin contrato salvo que quieras solo asistencia conversacional.
6. Usá `aek build tarea-01 --agent codex` si ese fue el cliente acordado. En modalidad de texto, `aek build tarea-01` consume el permiso al imprimir. En el cliente interactivo respetá la fase. No cambies permisos ni modo. Una sesión terminada con error no genera una emisión verificable.
7. Al terminar, salí del cliente y usá `aek verify tarea-01`. La CLI guarda el resultado, incluidos controles fallidos o desconocidos. El código 0 acredita los checks declarados, 1 significa HOLD y 2 indica entrada inválida o flujo bloqueado. El usuario sigue siendo responsable de inspeccionar el cambio.
8. `aek diagnose tarea-01` señala síntomas e historial de incidentes. Si corresponde, `aek repair tarea-01 'Hipótesis concreta sustentada por el fallo'` fija ese candidato. Revisá y repetí approve, build y verify. Se admiten hasta dos reparaciones por ciclo. Si el problema es un servicio ausente, restaurá el entorno y volvé a verificar. Para un cambio fuera de alcance se requiere reconciliación manual, sin descartar trabajo ajeno.
9. Pedí una revisión de lectura con `aek review tarea-01 --agent claude` si la política lo permite. Antes de registrar el cierre humano, usá `aek pack tarea-01` y revisá el diff, las pruebas, sus omisiones, el riesgo y la reversión. `aek signoff tarea-01` conserva una resolución local y no toca Git. La revisión del cliente y la firma humana tienen propósitos diferentes.
10. Generá el informe inglés con `aek pack tarea-01`. Para conservarlo localmente en macOS podés usar `aek pack tarea-01 | pbcopy` y revisar sus nombres de archivo antes de compartir. Un informe exportado es una instantánea. El comando recalcula la vigencia cada vez que se invoca.

## Qué puede afirmar un contrato

El JSON usa las claves exactas `allow` y `checks`. La lista de archivos es explícita, relativa a la raíz y sin glob. Cada ruta debe tener un control asociado. Se exige al menos un cambio visible y se rechazan cambios visibles no autorizados. No se exige que todos los archivos permitidos hayan cambiado. El ID de un check admite hasta 40 letras ASCII, dígitos, guion o guion bajo. Cada check requiere `id`, `kind` y `path`.

| Tipo | Campos adicionales | Propiedad observada |
|---|---|---|
| `json` | `expected` como valor JSON | Igualdad canónica del documento. Distingue booleanos y números. Rechaza claves repetidas. |
| `sha256` | `expected` hexadecimal minúsculo | Igualdad exacta de bytes con una referencia conocida. |
| `contains` | `expected` como texto literal | Presencia del texto. No demuestra que una afirmación sea cierta ni que una función opere. |
| `absent` | Ninguno | Ausencia del archivo en la instantánea visible, sin afirmar borrado físico. |
| `package` | Ninguno | La ruta apunta a la carpeta de paquete. Enumerá en allow cada archivo modificable. Valida solo el perfil textual del kit. |
| `triage` | `min_priority`, `max_review`, `max_false_priority` | Evalúa el conjunto de 16 registros incluido. Exige cero normales indebidos después de aplicar reglas. |
| `sandbox-json` | `image`, `input` y `expected` | Ejecuta un programa Python autocontenido. Recibe un valor JSON por stdin y devuelve otro por stdout. El host compara el resultado real con el esperado. |

Dos ejemplos completos están en [contract.json](../examples/pilot/contract.json) y [json-contract.json](../examples/pilot/json-contract.json). Para verificar una función general elegí casos normales, límites y negativos con varios controles independientes sobre la misma ruta. Una batería débil puede aprobar una implementación inútil. El verificador no adivina qué pruebas faltan.

La instantánea incluye archivos seguidos y nuevos no ignorados, bytes y bit ejecutable. No se permiten cambios preparados en el índice, enlaces visibles, submódulos ni archivos especiales. Límite por instantánea de 20.000 archivos y 64 MiB. Se comparan base, política, huella y candidato antes y después. No hay monitor de todos los cambios intermedios. No se cubren archivos ignorados, modificaciones externas ni variables remotas. Para monorepos grandes usá una copia acotada autorizada. Git, su configuración y sus filtros locales deben ser confiables.

### Prueba aislada opcional

Este ejemplo requiere sustituir el marcador por el digest validado de una imagen Python ya instalada. El kit nunca descarga imágenes. No uses un digest inventado. El identificador de la imagen y las entradas forman parte de la aprobación.

```json
{
  "allow": ["normalize.py"],
  "checks": [
    {
      "id": "empty",
      "kind": "sandbox-json",
      "path": "normalize.py",
      "image": "python@sha256:<digest-de-64-caracteres>",
      "input": [],
      "expected": []
    }
  ]
}
```

El control busca un socket Docker Unix local en `/var/run/docker.sock` o `~/.docker/run/docker.sock`. El daemon y la imagen deben ser confiables. El runner envía solo el archivo y su entrada por stdin. Usa usuario sin privilegios, raíz de solo lectura, sin red externa, sin montaje del host, sin capacidades Linux, sin privilegios adicionales, 128 MiB, 0,5 CPU, 32 procesos, 20 segundos por control y 64 KiB de salida. Al interrumpir intenta retirar el contenedor. Si falla el daemon revisá posibles residuos de nombre `aek-…`. Un fallo o timeout del proceso produce UNKNOWN. Una salida incorrecta produce FAIL. Ambos impiden el cierre. No hay fallback que ejecute el programa en el host.

El aislamiento solo aplica a este control. Los clientes interactivos y herramientas nativas pueden crear procesos, cargar configuraciones o contactar servicios según sus permisos. Los flags solicitados, el digest del ejecutable y la lista reducida de variables de entorno no equivalen a mediación por acción ni autentican la versión remota del modelo. Para código no confiable necesitás un entorno de ejecución autorizado que proteja también el cliente, las credenciales, el estado y los verificadores.

## Gobernanza local, consultas y panel experimental

El [ejemplo de política](../examples/pilot/policy.json) es para práctica y permite únicamente texto. `expires_utc` es un timestamp Unix en segundos. `owner` y `data_class` son etiquetas declaradas, no autorización corporativa ni detección automática de datos. `clients` restringe texto, Codex y Claude. Los clientes reales requieren un identificador de modelo en `models`. `repairs` vale 0, 1 o 2. `panel` puede hacer obligatoria la segunda revisión. `isolation` admite `data-only`, `allow-sandbox` o `require-sandbox`. El último exige al menos una prueba dinámica. Las restricciones de aislamiento se aplican a los checks del motor y solo se transmiten como instrucciones a la sesión del cliente.

El protocolo adapta los seis artefactos de SASE. El objetivo, diseño y contrato forman el BriefingScript. La máquina de estados y los presupuestos definen el LoopScript. Las guías más las lecciones procedimentales revisadas hacen de MentorScript. `consult` conserva la duda y el contexto de tarea. `resolve` y `signoff` registran resoluciones versionadas. `pack` produce la parte verificable del Merge-Readiness Pack. Completá el contexto, la decisión y la reversión con [handoff-en.md](../templates/handoff-en.md). No envía informes a otros sistemas.

Tras un PASS, `aek panel tarea-01` emite dos pedidos JSON individuales, uno de corrección y otro de operación. Entregá cada pedido a un revisor distinto junto con acceso autorizado al mismo candidato. Cada revisor devuelve solo la estructura de `output` y elige un veredicto y fundamento concreto. Importá las dos respuestas con `aek panel tarea-01 --reports /ruta/a.json /ruta/b.json`. Los roles duplicados, otra evidencia, un desacuerdo o una respuesta desconocida impiden cerrar. Una vez iniciado el panel, repetir verify exige nuevos informes. El kit registra los digests. Preservá los originales en almacenamiento autorizado. No verifica identidad ni independencia entre revisores. No lanza agentes autónomos ni asume que un voto mayoritario demuestra corrección.

## Memoria y autorización de capacidades

Las notas se separan por ruta absoluta del proyecto. No se recuperan por defecto. Ejemplo de incorporación humana de un aprendizaje.

```bash
aek propose tarea-01 snapshot 'Mantener el último conjunto completo ante una importación parcial.' --kind procedural --test 'Parcial seguido de replay no genera altas'
aek promote tarea-01 snapshot --evidence 'Revisión humana y evidencia de replay en el entorno aprobado' --days 30
aek recall tarea-01 snapshot
```

Elegí `episodic` para un incidente, `semantic` para un hecho y `procedural` para un método. `--link otra-nota` en propose relaciona nodos. Al crear otra tarea en la misma ruta, `aek plan tarea-02 --memory snapshot --graph` agrega opcionalmente un salto de relaciones explícitas, hasta seis notas en total. Sin `--graph` solo se incluye la selección directa. El texto se adjunta al diseño, sin autoridad para modificar restricciones. `aek forget tarea-01 snapshot` retira la nota, bloquea usos dependientes vigentes y conserva la marca de retiro. No borra copias previas en historiales ni servicios remotos.

Para un paquete textual ya inspeccionado, `aek trust tarea-01 /ruta/paquete --tier T2 --source 'origen y revisión' --days 7` guarda la política fuera del paquete. `aek material tarea-01` inspecciona la proyección habilitada y `aek untrust tarea-01` revoca la tarea. El paquete se lee localmente para validar estructura e integridad incluso en T1. El nivel controla lo que se expone después.

| Nivel | Permiso del kit |
|---|---|
| T1 | Exponer nombre y descripción. Incluso esos campos pueden sesgar al modelo. |
| T2 | Inspeccionar el cuerpo como texto sin adjuntarlo a un agente. |
| T3 | Usar `plan --attach` previa aprobación interactiva para esa inclusión. |
| T4 | Repetir `plan --attach` en esa tarea sin nuevo desafío por inclusión, manteniendo la aprobación obligatoria de build. |

Solo se permite un paquete por tarea. Ningún nivel instala plugins o ejecuta automáticamente scripts. Cambios de contenido o caducidad bloquean el uso dependiente. Las capacidades registradas directamente en el cliente quedan fuera de este mecanismo. Los metadatos de la propia Skill nunca elevan su nivel.

## Auditoría y estudios

`aek audit tarea-01` valida una cadena de eventos y muestra su extremo. Incluye decisiones humanas y datos de la operación. Puede contener material confidencial. No se almacena razonamiento privado ni la transcripción del cliente. Una persona con acceso al mismo usuario puede reescribir toda la cadena o restaurar una versión anterior. Para detectar esa clase de alteración se requiere conservar el extremo en un servicio independiente. El historial por sí solo no es inmutable. No hay replicación ni borrado automático.

`aek study examples/study.jsonl` compara dos brazos por tarea usando cuatro evaluaciones por brazo. El modelo debe cumplir el contrato semántico, la memoria debe recuperar evidencia correcta y vigente, las herramientas deben actuar como se autorizó y el entorno debe preservar límites y estado. Cada resultado es PASS, FAIL o UNKNOWN. Para un pilar sin uso, declaralo PASS únicamente si verificaste que su ausencia era la conducta exigida. Etiquetá `gold` por adjudicación independiente, `decision` por resultado del proceso y `judge` y `reverse` por un juez con orden normal e invertido. Un éxito requiere aceptación, gold positivo y los cuatro pilares positivos. Si falta evidencia no cuentes el caso como éxito. El estudio mide acuerdo y sensibilidad al orden, sin entrenar un calibrador probabilístico.

Las tasas del estudio son descriptivas. La proyección de intervalos supone tareas independientes. Reportá por separado el costo de intervención humana y el técnico. Usá [la matriz de evaluación](Comparativa-v0.2.md) para decidir qué hipótesis llevar a un piloto.
