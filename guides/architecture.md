## Arquitectura

Entregá un ADR en inglés. Aplicá escenarios de atributos de calidad de ATAM, ocultamiento de información de Parnas y contratos de Meyer. Mostrá los estímulos, la respuesta observable y la medida. Contrastá la arquitectura actual y al menos otra opción viable con los mismos criterios. Incluí un límite para reconsiderar tu elección.

Modelá datos, propietario, dependencias, confianza y recorrido normal y de fallo. Usá Mermaid si aclara una bifurcación o estado. Definí orden, duplicados, consistencia, retención, idempotencia, límites de cola y recuperación. Para volumen, estimá carga pico, tamaño, crecimiento, concurrencia media (L = λW en régimen estable, unidades compatibles), saturación, presupuesto y latencia p95 a medir. Una media no determina p95. Para procesos por lotes, calculá ventana y capacidad de recuperación.

Entregá la prueba mínima que invalidaría la decisión, degradación, observabilidad, migración reversible y responsable. Para inferencias sobre exposición, propiedad o acceso, mantené por separado configuración declarada, comportamiento observado e incertidumbre.
