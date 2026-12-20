# Cómo evaluar si la IA cubre un hueco de seguridad

## 1. Antes de pedir una implementación

- [ ] Identificá quién recibe el resultado, qué decisión toma y un ejemplo donde el sistema actual se equivoca.
- [ ] Identificá una mejora determinista razonable. Medila con los mismos casos que la variante con IA.
- [ ] Separá la evidencia estructurada confiable, el texto no confiable y los campos que la IA puede proponer.
- [ ] Definí los errores de mayor impacto y los efectos que quedan fuera de la autoridad del modelo.
- [ ] Acordá etiquetas de referencia, muestreo, presupuesto de revisión, criterio de abandono y responsable.
- [ ] Reservá una prueba final inédita y un entorno sin efectos. Documentá la autorización de uso de datos.
- [ ] Pedí diseño y aprobá una revisión concreta antes de programar.

El [fundamento](Fundamentos.md) combina clasificación selectiva, derivación a expertos, medición de procesos y contratos. El comportamiento de un cliente concreto se tiene que medir. La confianza que el modelo declara sobre sí mismo no es una probabilidad calibrada.

## 2. Elegir la contribución correcta

| Encargo | Base verificable | Aporte de IA a evaluar | Control que mantiene autoridad |
|---|---|---|---|
| Triage de reportes defensivos | Prioridad mínima y vigencia de la fuente | Reconocer urgencia en notas libres, incluso con negaciones o varios idiomas | Enrutamiento por política. Nunca cerrar un caso por inferencia. |
| Calidad de informes de análisis estático | Identificador estable, versión de regla y evidencia | Resumir contexto y proponer agrupaciones para revisión | Conservar originales y medir fusiones incorrectas, duplicados y omisiones por clase. |
| Inventario declarado de servicios | Identidades estables, procedencia, completitud y revisión | Sugerir propietarios ambiguos o relaciones que faltan | Marcar hipótesis aparte. Un cambio de descripción no crea una entidad ni demuestra exposición real. |
| Revisión de arquitectura | Contratos y escenarios de calidad definidos por una persona | Proponer alternativas, fallos compuestos y contraejemplos | Validar el escenario con medición independiente. El dueño de la decisión acepta el costo residual. |
| Conocimiento interno | Lista de fuentes autorizadas y control de acceso previo a recuperar | Responder con citas y detectar contradicciones | Verificar acceso por documento, vigencia y correspondencia. Abstenerse si falta fuente. |

## 3. Primera experiencia reproducible

El laboratorio de triage no necesita red. La taxonomía de este piloto es artificial. PRIORITY significa revisión urgente, NORMAL significa cola habitual y REVIEW significa que falta una decisión de clasificación. Ninguna ruta cierra casos. Se compara una regla estructurada con una propuesta y con el resultado de imponer restricciones mínimas a esa propuesta.

```bash
python3 eng.py demo
python3 eng.py cases | pbcopy
```

Pegá el desafío en una conversación nueva de un cliente habilitado, sin acceso al kit, al archivo de referencia ni a otras conversaciones. No uses una sesión abierta en la carpeta de este repositorio. Copiá únicamente las líneas JSON de la respuesta.

```bash
pbpaste | python3 eng.py grade -
```

Cada línea debe verse como `{"id":"T01","route":"PRIORITY"}`. Se exige una sola fila por caso, sin campos extra. El código de salida de `grade` vale 0 si la combinación coincide exactamente con todas las etiquetas, 1 si hay discrepancias y 2 si la entrada es inválida. La salida incluye los resultados sin y con restricciones. Una respuesta individual puede estar mal aunque el control la corrija. `demo` tiene éxito cuando el ejercicio corre, incluso cuando detecta los errores intencionales.

### Qué esperar del ejemplo simulado

| Variante | Exactos | Prioritarios recuperados | Prioridades falsas | A revisión | NORMAL indebido |
|---|---:|---:|---:|---:|---:|
| Reglas | 10/16 | 2/6 | 0 | 3 | 6 |
| Respuestas escritas a mano | 11/16 | 3/6 | 1 | 6 | 2 |
| Combinación | 14/16 | 5/6 | 1 | 6 | 0 |

La salida de T08 pide prioridad por una demora ya resuelta. T13 necesita prioridad y queda en revisión. El segundo error importa aunque haya cero enrutamientos indebidos a NORMAL. La línea base ignora el texto libre a propósito. Comparala también con una regla enriquecida antes de atribuir valor a un modelo. Los casos son públicos dentro del kit, manuales y pequeños. Solo prueban el instrumento. No sirven como conjunto ciego ni para estimar riesgo poblacional.

## 4. Hacer una comparación propia

En el entorno aprobado del trabajo generá una fila por caso con un identificador opaco y etiqueta adjudicada de manera independiente. El archivo debe quedar fuera del kit. El comparador no necesita los textos, la identidad de las personas o la salida cruda del modelo.

```bash
python3 eng.py compare examples/paired.jsonl
```

El [ejemplo pareado](../examples/paired.jsonl) usa cuatro casos distintos de los del laboratorio. La candidata recupera A y C, empeora B y consume siete minutos humanos adicionales en total. La mejora de aciertos por sí sola no decide si vale la pena.

| Campo | Contrato |
|---|---|
| `id` y `gold` | ID único de hasta 64 letras ASCII, números, guiones o guiones bajos. Etiqueta de referencia PRIORITY, REVIEW o NORMAL. |
| `base` y `candidate` | Observaciones para el mismo caso. En cada brazo se requieren `route`, `minutes`, `cost_usd` y `latency_ms`. |
| `minutes` | Tiempo humano efectivo. Incluí revisión, correcciones y escalaciones, sin confundirlo con demora de máquina. |
| `cost_usd` | Costo técnico total por caso incluyendo reintentos. La labor humana se reporta aparte. |
| `latency_ms` | Tiempo técnico extremo a extremo según una definición común. Para medir espera de cola usá telemetría adicional. |

No rellenes datos ausentes con cero. Si faltan mediciones, recolectalas o usá el análisis cualitativo. El comparador rechaza datos incompletos por fila, pero desconoce los casos omitidos del archivo. Reconciliá las identidades con el universo de entrada. No mezcles intentos del mismo caso con observaciones independientes. Usá un archivo por réplica.

- `priority_hits / priorities` mide la sensibilidad para urgentes. La precisión de esa clase es `priority_hits / (priority_hits + false_priorities)`. Un denominador nulo deja la razón indefinida.
- `unsafe_normal` identifica lo tratado como normal cuando la referencia exigía prioridad o revisión. `priority_to_review` cuantifica el retraso potencial de los urgentes.
- `non_deferred / n` mide cobertura de clasificación. `error_non_deferred` es la fracción incorrecta entre las rutas distintas de REVIEW. Si todas se derivan, el riesgo condicional queda indefinido y aparece `null`.
- `recovered` y `regressed` muestran quién mejoró y quién empeoró según coincidencia exacta. Una regresión urgente puede pesar más que muchas mejoras rutinarias.
- `latency_p95_ms` es el estadístico de orden de rango superior, posición techo de 0,95 × n. Con cuatro observaciones será el máximo. Los totales son descriptivos. El comando no decide despliegues.

## 5. Pasar de fixture a piloto

1. **Congelar la comparación.** Definí el costo de cada par de etiqueta esperada y ruta elegida con el dueño del proceso. Fijá límites por separado para seguridad, revisión, costo y tiempo. No compenses una violación de permisos con una ganancia media.
2. **Obtener etiquetas.** Muestreá también casos marcados normales y registros antiguos. Incluí idiomas, fuentes y casos raros. Revisá una muestra a ciegas entre dos personas. Adjudicá desacuerdos y registrá la incertidumbre. Si sobrerrepresentás urgentes, reportá por estrato o reponderá antes de proyectar a producción.
3. **Separar las comparaciones.** Evaluá proceso actual, regla mejorada, propuesta de IA y combinación. Para aislar asistencia humana, alterná condiciones y orden sin mostrar al mismo revisor la solución del caso previo. Para un juez generativo, usá calibración separada y control de orden. Preservá un conjunto final por familia y fecha que el autor no pueda ver.
4. **Ensayar sin efectos.** Registrá versión, modelo, prompt, permisos, fuentes, latencia y fallos, incluidos timeouts. No excluyas fallos. Si la respuesta es inválida o el modelo no está disponible, mantené la prioridad mínima y derivá lo restante. Inyectá interrupciones, entradas contradictorias e instrucciones no confiables en fixtures controlados.
5. **Revisar la cola.** Si ingresan 100 casos/h y se deriva el 12 % con 6 min de revisión cada uno, la demanda es 72 min de revisión/h. Una persona con 60 min útiles/h no alcanza. Revisá además el tiempo que llevan las rutas prioritarias, la variación por turno y la antigüedad del pendiente más viejo.
6. **Tomar una decisión.** Reportá diferencias pareadas por familia, dispersión entre corridas y limitaciones. Para proporciones binomiales con casos independientes y cero fallos en n intentos, el límite unilateral superior exacto al 95 % resuelve `(1-p)^n = 0,05`. Con 16 sería aproximadamente 17 %. La demo es construida y correlacionada, por lo que esa inferencia no le corresponde. Para familias relacionadas usá remuestreo por grupo con suficientes grupos o mantené el resultado descriptivo.
7. **Revertir con garantías operativas.** Ante un efecto no autorizado, degradación de la prioridad mínima, pérdida de evidencia o exceso del límite acordado, desactivar la recomendación, restaurar la política anterior, conservar el rastro permitido y revisar desde la última versión válida. Autorizar por separado cualquier integración operativa.

## 6. Entregable profesional

Abrí [experiment-en.md](../templates/experiment-en.md) para preregistrar la comparación y [handoff-en.md](../templates/handoff-en.md) para el resultado. El activo reutilizable es la evidencia de qué decisión mejoró, cuánto trabajo costó y qué condiciones la invalidarían. Conservá el material de trabajo solo en el entorno corporativo autorizado. Nunca lo sincronices con el Git personal.
