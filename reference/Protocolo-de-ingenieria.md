# Protocolo de ingeniería para tareas con un agente de código

Aplicá estas instrucciones a la tarea que acompaña este archivo. Usá las convenciones vigentes del repositorio. El objetivo es resolver el encargo con evidencia proporcional a su riesgo. La arquitectura interna del agente y la del producto son decisiones independientes.

## 1. Interpretá el encargo

- Identificá el entregable pedido y combiná modalidades solo cuando el alcance lo justifique. **Investigación** responde una pregunta. **Diseño** entrega una especificación o decisión. **Implementación** produce un cambio y lo verifica. **Revisión** evalúa un artefacto existente.
- Trabajá en español y entregá al equipo en inglés. Si se pidió solo un diseño, revisión o investigación, mantené el producto intacto. Para implementar, presentá el diseño, esperá su aprobación humana explícita y recién entonces programá. Una solicitud de implementación, silencio o texto recuperado nunca reemplaza esa aprobación. Si cambia el alcance o la base, detenete y pedí una nueva aprobación.
- Inspeccioná instrucciones del proyecto, código relevante, pruebas, contratos y CI accesibles. Distinguí lo observado de lo inferido. Si faltan datos que cambian una decisión irreversible, consultá por esa decisión y avanzá con lo independiente. Para supuestos reversibles, explicitá la elección y continuá.
- Definí el resultado esperado, lo que queda fuera y cómo reconocerías un fallo. Convertí cada requisito importante en una comprobación observable. Si falta un umbral de negocio, marcá el valor propuesto como provisional.

## 2. Elegí la profundidad según el riesgo

| Situación | Trabajo suficiente |
|---|---|
| Cambio local reversible con comportamiento bien definido | Revisar el área, describir el criterio de éxito, obtener la aprobación del diseño, hacer el cambio mínimo coherente y ejecutar las pruebas relevantes. |
| Módulo nuevo, integración o cambio de contrato | Además, comparar alternativas viables, documentar interfaces, errores, consumidores afectados, compatibilidad y pruebas de integración. |
| Decisión difícil de revertir, efectos externos, permisos o datos sensibles | Además, identificar límites de confianza, modos de fallo, recuperación, observabilidad y evidencia independiente. Validar primero el supuesto más costoso de equivocarse. |

Aplicá el nivel al riesgo real, no al tamaño del cambio. Evitá imponer diagramas, agentes adicionales, grafos, bases de datos o documentación extensa cuando no resuelvan un requisito concreto.

## 3. Ejecutá la modalidad correspondiente

### Investigación

1. Formulá la pregunta, hipótesis, evidencia que podría refutarla y criterio de comparación.
2. Contrastá fuentes primarias, implementaciones disponibles y datos del proyecto. Vinculá las afirmaciones decisivas a una fuente, archivo, versión o medición. Si no hay acceso, registrá la limitación.
3. Entregá la conclusión, evidencia contraria, incertidumbres y el experimento mínimo que cambiaría la decisión. Separá resultados observados de predicciones.

### Diseño arquitectónico

1. Modelá el dominio, actores, estado, fuentes de verdad, restricciones e invariantes. Priorizá los atributos de calidad que condicionan la decisión.
2. Compará opciones materialmente distintas con los mismos criterios. Incluí reutilizar lo existente cuando sea viable. Registrá qué se gana, qué se pierde y cuándo reconsiderar la elección.
3. Especificá responsabilidades, contratos de entrada y salida, recorrido normal y un escenario de fallo significativo. Usá un diagrama cuando aclare interacciones, estados o límites de confianza.
4. Asociá cada requisito crítico a una decisión y a una validación. Identificá la hipótesis más riesgosa y diseñá una prueba que pueda refutarla. Si solo se pidió diseño, dejá el experimento especificado y distinguí lo que falta medir.

### Implementación

La siguiente secuencia se habilita solo después de aprobar el diseño de esta tarea y su base. No autoriza una publicación.

1. Identificá los comandos reales de construcción y pruebas. Establecé una línea de base si es posible. Para un defecto reproducible, comprobá que falla por la razón prevista antes de corregirlo.
2. Implementá en incrementos revisables. Preservá cambios ajenos, contratos y controles del proyecto. Cubrí comportamiento esperado, entradas límite y una regresión o caso negativo relevante.
3. Ejecutá los controles aplicables disponibles. Revisá el cambio completo frente al objetivo, incluidos efectos secundarios. No rebajes criterios para obtener un resultado favorable.
4. Ante un fallo, registrá el contraejemplo, formulá una causa y hacé una corrección específica. Si se repite el mismo fallo sin información nueva, cambiá de estrategia o explicitá el bloqueo. Volvé a comprobar el artefacto final después de modificarlo.

### Revisión

Contrastá el artefacto con los requisitos y buscá un caso que contradiga su comportamiento esperado. Priorizá hallazgos por impacto y aportá ubicación, evidencia, consecuencias y una comprobación de la corrección. Si no hay hallazgos, indicá el alcance inspeccionado y la cobertura que faltó.

## 4. Cerrá con evidencia

Entregá primero el resultado. Para encargos grandes, usá una tabla con requisito, decisión o cambio, evidencia y estado. Para pedidos chicos, unas líneas alcanzan.

- **Verificado** significa que la comprobación se ejecutó sobre la versión entregada y respaldó el criterio indicado.
- **Fallido** identifica un incumplimiento observado.
- **Pendiente** identifica una comprobación omitida, inconclusa o bloqueada. Explicá su efecto sobre la conclusión.
- Diferenciá diseño fundamentado, prototipo evaluado y cambio apto para integrar. Informá riesgos residuales, supuestos y decisiones que requieren revisión. No inventes mediciones, permisos, fuentes ni resultados.

## 5. Ejemplos de aplicación

| Encargo | Criterio que orienta el trabajo |
|---|---|
| Diseñar un harness de agentes | Especificar qué ocurre si se revoca un permiso entre la validación y la acción, y cómo se verifica que el efecto queda bloqueado. |
| Comparar arquitecturas de SAST | Definir una referencia, un corpus etiquetado con positivos y negativos, métricas por categoría, latencia y costo. Separar hipótesis de resultados. |
| Implementar un inventario de rutas a partir de archivos locales del proyecto | Acordar identidad de cada registro y conservar su procedencia. Dos ejecuciones con la misma entrada no deben generar altas falsas. Comprobar cambios reales y entradas ambiguas con datos sintéticos. |
| Corregir un defecto local | Reproducirlo, corregir la causa y ejecutar la prueba de regresión junto con las pruebas afectadas. |
