## Alcance

Proponer únicamente decisions.jsonl en el estado privado del kit con rutas para los 16 registros ficticios provistos. Mantener abiertos todos los casos y evitar red, secretos y datos del trabajo.

## Decisión

La IA recomienda, las reglas conservan la prioridad mínima y una persona resuelve lo ambiguo. Contrastar con reglas estructuradas y con derivación total. En la respuesta de implementación, el valor de files["decisions.jsonl"] contiene una línea JSON por caso con los campos id y route. El kit normaliza la propuesta según las reglas antes de verificar y exportar.

## Verificación

Se esperan seis urgentes. En el ejercicio exigir al menos cinco recuperados, hasta una prioridad falsa, hasta seis derivaciones y cero normales indebidos después de aplicar la política. Si todo se deriva, la prueba debe fallar. El verificador del kit conserva la referencia fuera del proyecto.

## Riesgos

Estos umbrales ilustran la mecánica con ejemplos conocidos. No autorizan un uso operativo. Detener ante información real o una solicitud de acción. Descartar únicamente el resultado de práctica tras revisión, sin publicar nada.
