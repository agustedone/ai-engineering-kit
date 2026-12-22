# Guía local · v0.3

## Comprobación inicial

Corré `python3 eng.py validate --clients` para verificar la suite local y consultar la versión y ayuda de los clientes instalados. El resultado `LOCAL_CHECKS_PASS` describe los controles ejecutados. Revisá cada `UNVERIFIED`. Para probar Docker solo con una imagen Python local autorizada y fijada por digest, usá `python3 eng.py validate --image "$AEK_TEST_IMAGE"`. No intenta descargar imágenes.

`diagnose ID` devuelve `next`, la causa observada y los presupuestos disponibles. Si se interrumpe una exportación, descartá el archivo parcial. Revisá la huella antes de usar una nueva entrega. La descarga del flujo local no acredita recepción por otra persona.

El kit sigue separado del repositorio donde trabajás. Conservá Python 3.10 o posterior, Git y la biblioteca estándar. Las primeras pruebas funcionan sin red, modelos ni Docker. Para retomar el desarrollo del kit, leé [HANDOFF.md](../HANDOFF.md).

## Primera sesión en macOS

Entrá en la carpeta del kit. Si ya usabas otra versión, elegí una carpeta privada nueva para la v0.3 y mantené la anterior para volver atrás. El estado es texto plano. No apuntes dos versiones al mismo directorio.

```bash
export AEK_HOME="$HOME/.local/share/ai-engineering-kit-v03"
python3 eng.py --version
python3 eng.py doctor
python3 eng.py pilot
```

El piloto usa su propio directorio temporal. Leé el diseño. La primera autorización prueba una propuesta que deriva todo a revisión. El resultado esperado es `HOLD`. La segunda habilita una propuesta distinta. Revisá el resultado efectivo, las transformaciones y los dos errores residuales antes de decidir si aceptás el resultado de práctica. El cierre verifica la correspondencia de los datos exportados y la revocación, y borra el entorno temporal.

## Elegir el recorrido

| Necesidad | Recorrido |
|---|---|
| Investigar una idea | `new ID research` y `plan ID`. Pedí evidencia a favor y en contra. |
| Comparar arquitecturas | `new ID architecture` y `plan ID`. Usá `assess` para contrastar métricas. El análisis termina sin construir. |
| Auditar una propuesta | `new ID review` y `plan ID`. Registrá supuestos, riesgos y pruebas faltantes. |
| Construir una skill, plugin o harness | Elegí `skill`, `plugin` o `harness`. Definí rutas concretas y un contrato antes de autorizar. |
| Evaluar IA en procesos defensivos | Usá `security-ai` o `evaluation` con registros sintéticos o expresamente autorizados. Medí regresiones y carga humana. |
| Desarrollo general | `implement` con entrega mediada por defecto. |

## Ejemplo de arquitectura

```bash
python3 eng.py new inventario-01 architecture 'Compará dos diseños para procesar 30000 registros ficticios en cinco minutos. Incluí recuperación de una carga parcial.'
python3 eng.py plan inventario-01
python3 eng.py assess examples/architecture.json
```

`plan` sin cliente imprime el encargo. Podés usar `plan ID --agent codex` o `plan ID --agent claude` para abrir un cliente instalado con permisos propios. Revisá los límites del cliente antes de autorizar datos. Para preparar un archivo compatible copiá el esquema de [la decisión ilustrativa](../examples/architecture.json). En cada escenario `min` expresa el mínimo aceptable y `max` el techo tolerado. Compará alternativas con las mismas unidades. Toda medición debe declarar su procedencia. El ejemplo solo contiene estimaciones.

`assess` devuelve `HOLD` si el diseño elegido viola una restricción o hay otro igual o mejor en todas las dimensiones y estrictamente mejor en alguna. Un `PASS` no certifica la veracidad de los números. Para implementar el diseño creá una segunda tarea de construcción y adjuntá el registro mediante `design ID archivo.md --contract contrato.json --decision decision.json`. La huella de aprobación incluye el registro.

## Entrega mediada

Ejemplo de práctica sin datos internos. Conservá la salida del asistente fuera del proyecto de destino y del kit.

```bash
python3 eng.py cases | python3 eng.py new practica-01 security-ai -
python3 eng.py plan practica-01
python3 eng.py design practica-01 examples/pilot/design.md --contract examples/pilot/contract.json
python3 eng.py approve practica-01
python3 eng.py build practica-01
```

El último comando consume la autorización e imprime el encargo. Pasalo a una sesión autorizada, sin herramientas ni acceso de escritura. El cliente externo debe devolver un solo objeto con `ticket` y `files`. Cada valor del mapa es el texto completo del archivo. En este ejemplo, las decisiones JSONL se codifican como una cadena dentro de `files["decisions.jsonl"]`. En Mac, con la respuesta en el portapapeles, usá lo siguiente.

```bash
pbpaste | python3 eng.py submit practica-01
python3 eng.py verify practica-01
python3 eng.py diagnose practica-01
python3 eng.py inspect practica-01
python3 eng.py pack practica-01
```

También podés usar `submit practica-01 "$HOME/propuesta.json"`. Solo se admite una entrega válida por emisión. Límite de 1 MiB de entrada y 64 archivos de texto. La aprobación habilita una emisión y el plazo de 60 minutos también limita la recepción. Las revisiones y exportaciones posteriores revalidan vigencia de políticas, estado y contenido. El plazo inicial no es una fecha de caducidad del informe.

Si el estado es `READY`, verificá los errores residuales y decidí de manera independiente. El siguiente comando requiere terminal interactiva.

```bash
python3 eng.py signoff practica-01
python3 eng.py export practica-01
```

`export` imprime un sobre JSON. Su campo `files` contiene la entrega efectiva. El kit no aplica el resultado al proyecto. Guardá las salidas en almacenamiento autorizado. Una redirección de shell puede truncar un archivo existente incluso si el comando falla. Para invalidar futuras entregas usá `revoke practica-01`.

### Si algo falla

| Resultado | Acción |
|---|---|
| `SCOPE` o `STALE` | Identificá el cambio de base, alcance o política. Preservá el trabajo y volvé a planificar. |
| `INCONCLUSIVE` | Falta evidencia. Revisá entorno, límites o ejecución de la prueba. No consumas una reparación de producto. |
| `REPAIR` | `repair ID "hipótesis respaldada por evidencia"`, luego `approve`, `build`, nuevo `submit` y `verify`. |
| `WAIT_FOR_REVIEW` | `panel ID` genera dos solicitudes. Usá `panel ID --reports correccion.json operaciones.json` con dos roles, identificadores declarados distintos, hallazgos y la huella vigente. |
| `REVIEW_DISAGREEMENT` | Corregí con autorización nueva o reformulá el diseño. Una decisión negativa bloquea la sustitución silenciosa del panel. |

Por defecto hay dos verificaciones por emisión y dos reparaciones por plan. Una política externa puede bajar esos límites. Un nuevo plan invalida las decisiones previas. Una reverificación también exige inspección y cierre nuevos.

## Edición directa y límites

Para un destino ya existente, pasá `--repo /ruta/absoluta` a `new`. En `design` elegí explícitamente `--direct --agent codex` o `--direct --agent claude` y repetí el mismo cliente en `build`. La edición directa también admite operador manual con `--direct`. Si hay política, debe admitir `allow_direct: true` y el perfil elegido. El cliente conserva su autoridad. En este modo se verifica el árbol de trabajo, se omiten `submit` y `export` y se revisa el diff real antes de integrar. Las acciones del cliente no quedan encerradas por el verificador. Solo el control `sandbox-json` utiliza Docker local restringido.

## Arquitecturas con requisitos trazables

```bash
python3 eng.py assess examples/plugin-harness.json
python3 eng.py assess examples/batch-inventory.json
```

En cada escenario podés agregar `trace` con `control`, `experiment`, `residual_risk` y `reversal`. Cuando el registro se vincula con `design --decision`, un control diferente de `manual` debe existir en el contrato. Revisá los pendientes del informe. Para `basis: measured` indicá `unit` y `artifact_sha256`. El kit compara la unidad y valida el formato de la huella. La comprobación de la fuente sigue a cargo del evaluador.

## Experimentos

```bash
python3 eng.py demo
python3 -m reference.check_release
python3 eng.py study examples/study.jsonl
python3 eng.py study examples/study.jsonl --protocol examples/protocol.json
```

El último comando debe devolver código 1 y `STOP` en esta muestra. La variante acepta un caso crítico incorrecto. El protocolo fija IDs y límites por brazo. Guardá su versión antes de iniciar una evaluación real. El programa comprueba correspondencia con el protocolo provisto, sin acreditar la fecha de registro ni el origen de las observaciones.

Para un estudio real fijá los parámetros antes de observar tareas reservadas. `python3 eng.py power 100 0.4 0.2` calcula la potencia bajo supuestos ilustrativos. `register protocolo.json` genera una secuencia aleatoria equilibrada y un recibo. Guardalo en almacenamiento versionado independiente del kit. `study resultados.jsonl --protocol protocolo.json --registration recibo.json` exige un recibo coincidente en el modo de campo. Consultá [el protocolo completo](Validation-v0.3.md) para las unidades, el formato y los límites.

Para medir recuperación en una sola operación usá `recall ID nota --relevant esperada --compare`. Para medir recuperación de notas ya revisadas, repetí `recall ID nota --relevant esperada` con y sin `--graph`, pasando un `--relevant` por cada etiqueta humana. Compará precisión, cobertura y bytes de contexto sobre tareas reservadas.
