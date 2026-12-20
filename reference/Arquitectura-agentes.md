# Arquitectura de referencia para agentes de ingeniería de software

## 1. Topología y arquitectura de referencia

**Decisión.** Para mantenimiento de repositorios versionados, propongo un grafo dirigido con ciclos de reparación acotados, una autoridad lógica por tarea y un verificador separado del generador de código. Empezaría con un agente que propone cambios. Agregaría trabajadores paralelos únicamente en subtareas suficientemente independientes y después de medir su contribución. El resultado normal es un candidato verificable para integración. Publicar en producción requiere una autorización propia.

**Criterio de elección.** Supongo que una falsa aceptación es más costosa que derivar un cambio a revisión y que existe alguna forma de ejecutar comprobaciones independientes. Primero se descartan las configuraciones que violan restricciones de permisos, integridad o riesgo. Entre las restantes se busca maximizar tareas correctamente resueltas por presupuesto, respetando el límite de latencia p95 y la capacidad de revisión humana. Una tarea escalada se cuenta por separado. Si la organización no fijó esos límites, se presenta la frontera de Pareto. [Kapoor et al., TMLR 2025](https://collaborate.princeton.edu/en/publications/ai-agents-that-matter/) motivan evaluar costo y calidad conjuntamente.

La arquitectura completa es una propuesta de ingeniería. Los vínculos identifican resultados publicados que justifican mecanismos concretos. Las analogías cognitivas orientan la descomposición. Las garantías matemáticas quedan restringidas al modelo y a los supuestos que las acompañan.

### Flujo de control y datos

Las flechas continuas representan órdenes o transiciones y las discontinuas transportan datos. La ruta de reparación siempre vuelve al controlador. El nodo de aceptación es una función protegida de ese controlador y consume un informe vinculado al candidato. Las herramientas carecen de una ruta directa a la rama protegida.

```mermaid
flowchart TD
    U["Tarea, contrato y permisos"] --> O["Orquestador con estado"]
    O --> P["Planificador jerárquico"]
    M[("Memoria versionada")] -. evidencia .-> P
    P -. plan propuesto .-> O
    O --> G{"Política de acción"}
    G -->|Permitida| X["Ejecutor aislado"]
    G -->|Denegada| H["Bloqueo o revisión"]
    X --> T["Herramientas y copia de trabajo"]
    T -. observaciones .-> O
    T -. candidato inmutable .-> V["Verificador independiente"]
    U -. criterios protegidos .-> V
    V -. informe .-> D{"Control de aceptación"}
    V -. contraejemplo .-> C["Crítico"]
    C -. diagnóstico .-> O
    O -. estado y presupuesto .-> D
    O -. eventos .-> M
    D -->|Reparación viable| O
    D -->|Inconcluso o agotado| H
    D -->|Conforme y vigente| A["Candidato aceptado"]
```

### Un lazo cerrado con dos escalas de tiempo

El **lazo interno** opera sobre una tarea. La referencia es el contrato de aceptación, la planta es el entorno de trabajo, los actuadores son las herramientas y los sensores son pruebas, compilador y verificadores. El estado real $x_t$ incluye dependencias y condiciones que el agente puede desconocer. La observación $y_t=h(x_t,\nu_t)$ puede ser parcial o ruidosa. Las ecuaciones separan la propuesta probabilística de la acción que el monitor autoriza y de la transición que se registra.

$$
\hat a_t\sim\pi_\theta(\cdot\mid s_t,c_t),\qquad
a_t=G(s_t,\hat a_t),\qquad
x_{t+1}=F(x_t,a_t,w_t),\qquad
s_{t+1}=\delta(s_t,a_t,y_{t+1}).
$$

Aquí $s_t$ es el estado registrado, $c_t$ el contexto seleccionado, $w_t$ una perturbación como un cambio concurrente y $G$ el monitor que permite una acción o devuelve una denegación sin efecto. El reductor $\delta$ es determinista para la misma secuencia de eventos y versiones. La política generativa y el entorno pueden variar.

El **lazo externo** evalúa cohortes de tareas terminadas. Decide si una nueva política de recuperación, un cambio de modelo o un método de planificación merece desplegarse. Congelar las versiones durante cada episodio evita que el propio agente cambie su criterio de éxito. Una revocación de seguridad sí se aplica de inmediato y obliga a revalidar. [Hellerstein, Singhal y Wang, 2009](https://doi.org/10.1109/TNSM.2009.04.090401) fundamentan el uso de realimentación en sistemas de cómputo. [Schermann et al., 2018](https://doi.org/10.1016/j.infsof.2018.02.010) estudian experimentación continua.

Una etapa lineal es suficiente cuando sus entradas están cerradas y una comprobación no cambia la próxima acción. El ciclo se justifica cuando un contraejemplo modifica el plan. Dentro de cada intento, un grafo acíclico ordena dependencias y permite ejecutar comprobaciones independientes en paralelo. El control cerrado por sí solo no demuestra estabilidad, completitud ni mejora monotónica. Una prueba intermitente puede inducir oscilaciones.

### Responsabilidades, contratos y fundamento

La partición sigue el criterio de [Parnas, 1972](https://doi.org/10.1145/361598.361623). Cada módulo encapsula una decisión que puede cambiar, por ejemplo el algoritmo de recuperación, el entorno de ejecución o la política de autorización. Los límites son lógicos y pueden implementarse en un proceso cuando compartan confianza. El código candidato requiere aislamiento efectivo.

| Componente | Contrato operativo | Fundamento y alcance |
|---|---|---|
| Orquestador | Consume eventos tipados, verifica la versión esperada, reserva presupuesto antes de delegar y escribe el estado de la tarea. Su salida es una transición auditable. | [CoALA, TMLR 2024](https://openreview.net/pdf?id=1i6ZCvflQJ) organiza memoria, acciones y decisión. [Control por realimentación](https://doi.org/10.1109/TNSM.2009.04.090401) motiva el uso de mediciones externas. |
| Planificador | Convierte un objetivo en subtareas con precondiciones, efectos esperados, precedencia y condición de salida. Solo las operaciones primitivas permitidas se ejecutan. | [Erol, Hendler y Nau, AAAI 1994](https://aaai.org/papers/01123-aaai94-173-htn-planning-complexity-and-expressivity/) caracterizan la planificación HTN y sus límites. El catálogo de métodos y el límite de profundidad son decisiones de esta propuesta. |
| Ejecutor | Recibe una operación autorizada, una copia de trabajo y un límite. Devuelve un delta, consumo observado y referencias a resultados. | [ReAct, ICLR 2023](https://openreview.net/pdf?id=WE_vluYUL-X) alterna decisión, acción y observación. [SWE-agent, NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/5a7c947568c1b1328ccc5230172e1e7c-Abstract-Conference.html) aporta evidencia específica sobre interfaces para tareas de software. |
| Crítico | Lee fallos y plantea una causa alternativa, una prueba discriminante y el cambio mínimo sugerido. No puede cambiar veredictos. | [Reflexion, NeurIPS 2023](https://proceedings.neurips.cc/paper/2023/hash/1b44b878bb782e6954cd888628510e90-Abstract-Conference.html) reutiliza retroalimentación en memoria episódica. [Huang et al., ICLR 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/8b4add8b0aa8749d80a34ca5d941c355-Abstract-Conference.html) muestran límites de la revisión puramente interna. |
| Verificador y control de aceptación | Un proceso protegido realiza pruebas y emite evidencia. Una regla independiente decide si esa evidencia satisface el contrato para el candidato actual. | [Meyer, 1992](https://doi.org/10.1109/2.161279), [Hoare, 1969](https://doi.org/10.1145/363235.363259) y [UTBoost, ACL 2025](https://aclanthology.org/2025.acl-long.189/) justifican explicitar obligaciones y examinar los oráculos. |
| Memoria | Recupera afirmaciones con procedencia, versión y visibilidad. Separa una hipótesis de un hecho comprobado. | [Tulving, 1987](https://pubmed.ncbi.nlm.nih.gov/3305441/), [CoALA](https://openreview.net/pdf?id=1i6ZCvflQJ) y [Buneman, Khanna y Tan, ICDT 2001](https://doi.org/10.1007/3-540-44503-X_20). |
| Entorno y herramientas | Un mediador controla operación, argumentos, recursos y destino. El código candidato se ejecuta sin credenciales del controlador. | [Saltzer y Schroeder, 1975](https://doi.org/10.1109/PROC.1975.9939), [Schneider, 2000](https://doi.org/10.1145/353323.353382) y [Agache et al., NSDI 2020](https://www.usenix.org/conference/nsdi20/presentation/agache). |

### Del razonamiento rápido a la planificación deliberada

La distinción entre Sistema 1 y Sistema 2 de [Kahneman, 2003](https://pubmed.ncbi.nlm.nih.gov/14584987/), matizada por [Evans y Stanovich, 2013](https://www.psychologicalscience.org/journals/perspectives/1745691612460685/), inspira dos políticas de asignación de cómputo. La analogía no implica que un LLM posea dos mecanismos psicológicos identificables.

- **Ruta rápida.** Un cambio local, reversible y con un oráculo claro recibe un plan directo. Se mantienen todas las comprobaciones obligatorias.
- **Ruta deliberada.** Si hay contratos incompatibles, múltiples módulos afectados o un fallo no explicado, se descompone el problema. Se exploran alternativas con una búsqueda acotada inspirada en [Tree of Thoughts, NeurIPS 2023](https://proceedings.neurips.cc/paper_files/paper/2023/hash/271db9922b8d1f4dd7aaef84ed5ac703-Abstract-Conference.html). Se comparan artefactos observables, como dos contratos de API y sus efectos sobre clientes. Se descarta temprano cualquier alternativa que incumpla una restricción dura. El artículo original evalúa otros dominios y su beneficio en mantenimiento debe medirse.

**Ejemplo transversal.** Para evitar que la reentrega de un evento duplique la creación de un ticket, el método HTN exige localizar la autoridad que identifica al evento, reproducir la duplicación, especificar el efecto único, contrastar alternativas, modificar y comprobar. El estudio del contrato del receptor y la reproducción local pueden avanzar en paralelo. Diseñar el reintento depende de conocer las garantías del receptor. Si el destino ya creó el ticket y se perdió la respuesta, un registro local pendiente admite dos explicaciones incompatibles. Hace falta una operación idempotente en destino o reconciliar por una clave estable antes de repetir. [Lee et al., SOSP 2015](https://doi.org/10.1145/2815400.2815416) muestran qué infraestructura adicional exige evitar duplicación de efectos.

### Coordinación multiagente y consenso

**Paso de mensajes.** Siguiendo a [Hewitt, Bishop y Steiger, IJCAI 1973](https://ijcai.org/proceedings/1973/31) y [Lamport, 1978](https://doi.org/10.1145/359545.359563), cada trabajador conserva estado privado y envía un sobre con `task_id, attempt, msg_id, parent_id, base, expected_version, capability_ref, input_ref, result_ref`. El receptor autentica al emisor y comprueba el alcance de la referencia. Una relación causal se reconstruye a partir de eventos, versiones y dependencias. La hora de pared por sí sola es insuficiente.

**Conflictos.** Cada trabajador escribe en una copia independiente. El coordinador consolida mediante control de concurrencia optimista y vuelve a comprobar la composición. Dos parches sin archivos en común pueden violar juntos una invariante compartida. Una respuesta tardía de un intento vencido se archiva y carece de autoridad sobre la tarea actual. La deduplicación de mensajes y el efecto externo requieren garantías separadas. Véanse [Kung y Robinson, 1981](https://doi.org/10.1145/319566.319567) y [RIFL](https://doi.org/10.1145/2815400.2815416).

**Teoría de juegos.** En una ronda finita de asignación, sea $z_i$ la subtarea elegida por el trabajador $i$. Propongo un juego de interés común con $u_i(z)=\Phi(z)$, donde $\Phi$ es cobertura útil estimada menos costo y conflictos, sobre asignaciones autorizadas. Es un juego de potencial exacto por construcción. Con potencial fijo y movimientos unilaterales estrictamente mejores, cada cambio incrementa $\Phi$. En un conjunto finito no se repite un perfil y, si se itera hasta agotar mejoras, se alcanza un equilibrio puro local. La prueba deja de aplicar si los trabajadores cambian simultáneamente, el estimador varía o el presupuesto corta la búsqueda. El resultado se refiere a la asignación, no a la correctitud del parche. Si el coordinador puede resolver la asignación directamente, conviene hacerlo. [Monderer y Shapley, 1996](https://doi.org/10.1006/game.1996.0044).

**Consenso.** Una única autoridad lógica serializa cada tarea. En un nodo basta una transacción durable con control de versión. Si se replica el registro para tolerar caídas, [Raft, USENIX ATC 2014](https://www.usenix.org/conference/atc14/technical-sessions/presentation/ongaro) permite acordar el orden de comandos bajo su modelo de fallos. Al perder la mayoría se suspende la confirmación de escrituras. La corrección semántica requiere evidencia independiente, incluso con unanimidad de agentes. El estudio [MAST, NeurIPS 2025](https://proceedings.neurips.cc/paper_files/paper/2025/hash/b1041e52d3be19f0a9bc491657488e4a-Abstract-Datasets_and_Benchmarks_Track.html) documenta fallos de coordinación, diseño y verificación en más de 1.600 trazas de siete sistemas multiagente.

## 2. Taxonomía de memoria y gestión de estado

### Autoridad y ciclo de vida

El **estado de ejecución** es el registro que decide qué transición está permitida. Incluye identidad y versión de tarea, política efectiva, autorización, revisión base, plan pendiente, artefacto candidato, presupuesto restante y referencias a la evidencia. Se recupera desde una instantánea y los eventos posteriores. Ante una interrupción se reconcilian las operaciones pendientes antes de reanudarlas. Un resumen de conversación nunca basta para reconstruir permisos o resultados.

La taxonomía de [Tulving](https://pubmed.ncbi.nlm.nih.gov/3305441/) y su utilización funcional en [CoALA](https://openreview.net/pdf?id=1i6ZCvflQJ) inspiran los siguientes almacenes. La vigencia y la visibilidad se implementan siguiendo la procedencia de datos de [Buneman et al.](https://doi.org/10.1007/3-540-44503-X_20) y la mediación completa de [Saltzer y Schroeder](https://doi.org/10.1109/PROC.1975.9939).

| Memoria | Persistencia y lectura | Invalidación y olvido |
|---|---|---|
| De trabajo | Objetivo, restricciones, diferencia actual, símbolos implicados, último fallo y siguiente decisión. Se recompone en cada turno desde el estado autorizado. | Descartar fragmentos desplazados al completar la subtarea. Conservar las referencias a las fuentes y volver a consultarlas si cambia la revisión. |
| Episódica | Secuencia de intentos con identificador, acción, ámbito, resultado, costo y causa tentativa. Recuperar por tarea, firma del fallo y versión compatible. | Expirar diagnósticos según retención. Eliminar datos sensibles y conservar metadatos mínimos de auditoría solo donde corresponda. Una hipótesis fallida sigue etiquetada como tal. |
| Semántica | Hechos sobre símbolos, llamadas, propiedad de datos, contratos, decisiones y dependencias. Cada afirmación apunta a fuente, revisión y método de extracción. | Un cambio de dependencia invalida los hechos derivados afectados. Si la procedencia es incompleta, ampliar la invalidación o reconstruir el índice. |
| Procedimental | Métodos HTN, reglas de herramientas, recetas de prueba y procedimientos revisados. Se recuperan por operación, lenguaje y versión aplicable. | Nueva versión tras revisión externa, pruebas de regresión y autorización. Retirar una receta defectuosa y mantener disponible la última versión aprobada. |

**Promoción de memoria.** Una reflexión del crítico entra como hipótesis episódica. Para convertirla en una afirmación semántica se exige evidencia verificable y se registra su dominio de validez. Para convertirla en procedimiento se añade una prueba que falle cuando la regla es inadecuada y una revisión con facultades explícitas. Así se limita la propagación de diagnósticos incorrectos entre tareas. El agente puede proponer una regla y carece de permiso para instalarla en el mismo episodio.

**Olvido efectivo.** Mantener dependencias de derivación desde el documento a fragmentos, índices densos, resúmenes, aristas y cachés. Una revocación debe retirar la visibilidad antes de que termine el borrado físico. Para retención, separar metadatos de ejecución y contenido sensible. Un registro inmutable de eventos con referencias facilita la eliminación de objetos asociados, sujeta a la política de copias de seguridad. Comprobar que una consulta posterior del usuario revocado no devuelve el dato ni sus derivados.

### Recuperación y anclaje determinista

1. **Delimitar.** Aplicar identidad, repositorio, revisión y permiso de lectura antes de recuperar contenido. Asociar cada fragmento con `source_id, revision, locator, digest, extractor, visibility, validity`. Verificar el permiso nuevamente al materializar la referencia.
2. **Resolver referencias exactas.** Para el nombre de un método, su firma o la versión de una dependencia, consultar primero código, tabla de símbolos, manifiesto o contrato de esa revisión. Distinguir definiciones de usos y declarar los enlaces que el análisis estático no resuelva.
3. **Recuperar por similitud.** Para preguntas conceptuales combinar búsqueda léxica y recuperación densa. [DPR, EMNLP 2020](https://aclanthology.org/2020.emnlp-main.550/) y [RAG, NeurIPS 2020](https://proceedings.neurips.cc/paper/2020/hash/6b493230-Abstract.html) fundamentan la recuperación externa. Un puntaje de similitud sirve para ordenar candidatos, sin certificar la verdad de su contenido.
4. **Expandir el grafo cuando la pregunta sea relacional.** En el ejemplo, recorrer `evento → consumidor → cliente → contrato de idempotencia → prueba`. Limitar tipo de arista, profundidad y costo. Etiquetar por separado relaciones extraídas, inferidas y observadas en ejecución. [DraCo, ACL 2024](https://aclanthology.org/2024.acl-long.431/) estudia recuperación sobre flujo de datos para completar código y [G-Retriever, NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/efaf1c9726648c8ba363a5c927440529-Abstract.html) recuperación sobre grafos textuales. La variante de GraphRAG con resúmenes de comunidades, descrita en el manuscrito de [Edge et al.](https://arxiv.org/abs/2404.16130), se orienta a preguntas globales. Para decidir si un receptor soporta una clave de idempotencia, consultar su contrato vigente.
5. **Componer el contexto.** Reservar espacio para salida y observaciones. Eliminar duplicados y priorizar fuentes que cubran obligaciones aún abiertas. Colocar objetivos y restricciones críticas al inicio, y el último contraejemplo junto a la siguiente decisión. Si una obligación esencial queda fuera del presupuesto, dividir la tarea o derivar el caso.
6. **Comprobar.** Una afirmación como «el receptor elimina duplicados» debe especificar clave, alcance y ventana temporal. Validar mediante contrato versionado y, si corresponde, prueba de integración. Un digest prueba identidad del contenido bajo los supuestos habituales de integridad. Su significado requiere una comprobación adicional. Una contradicción sin resolver se conserva como `UNKNOWN`.

### Capacidad de la ventana y uso efectivo

Para una consulta y parámetros fijados, sea $X$ la información relevante que varía entre repositorios, $C$ el contexto de exactamente $B$ posiciones sobre un vocabulario finito $V$ con relleno y $Y$ la salida. Suponiendo la cadena de Markov $X\to C\to Y$, la desigualdad de procesamiento de datos y la máxima entropía acotan la información que puede transmitir la ventana.

$$
I(X;Y)\le I(X;C)\le H(C)\le B\log_2|V|.
$$

El límite cuenta bits posibles por llamada. Una fuente lateral, una nueva consulta a una herramienta o una memoria adicional obliga a ampliar la variable observada. Cuando dos repositorios requieren decisiones opuestas y producen exactamente el mismo contexto, con iguales probabilidades previas y sin otra información, cualquier decisor que deba elegir entre ambas respuestas acierta a lo sumo el 50 % en ese par. Volver a generar desde la misma observación no resuelve la ambigüedad. [Shannon, 1948](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf) y [desigualdad de procesamiento de datos](https://web.stanford.edu/class/ee377/lecture-notes.pdf#page=24).

La sensibilidad a la posición es un fenómeno empírico distinto. [Liu et al., TACL 2024](https://aclanthology.org/2024.tacl-1.9/) observaron degradación en el medio de contextos largos en preguntas multidocumento y recuperación de claves. Para comprobar la mitigación en código, mantener longitud y distractores fijos, permutar la ubicación de la evidencia decisiva y reportar el peor rendimiento posicional. Medir por separado cobertura del recuperador, exactitud de las referencias, uso correcto de la evidencia y resolución de la tarea. Una ablación de alcance limitado, [Khatri, REALM 2026](https://aclanthology.org/2026.realm-1.5/), tampoco encontró una mejora medible de correctitud por cambiar la estrategia de archivos de contexto en sus 17 tareas. El beneficio local sigue siendo una hipótesis a contrastar.

## 3. Metodología de desarrollo agéntico (SDLC para agentes)

El objeto que se versiona y despliega incluye modelo, instrucciones, contratos de herramientas, política, catálogo HTN, recuperador, índices, entorno de construcción, verificadores y rúbricas. [SWE-bench, ICLR 2024](https://openreview.net/pdf?id=VTF8yNQM66) ofrece tareas sobre repositorios reales. [SWT-Bench, NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/94f093b41fc2666376fb1f667fe282f3-Abstract-Conference.html) separa reproducir un problema de resolverlo. [Zhu et al., NeurIPS 2025](https://proceedings.neurips.cc/paper_files/paper/2025/hash/f316275b44ee2de533102913828a8107-Abstract-Datasets_and_Benchmarks_Track.html) examinan la calidad de las evaluaciones agénticas. La secuencia siguiente aplica esos resultados al proceso de ingeniería.

### Ciclo de desarrollo y criterios de avance

| Paso | Trabajo y evidencia requerida para avanzar | Base |
|---|---|---|
| 1. Fijar el dominio | Definir repositorios, clases de cambios, operaciones permitidas, efectos prohibidos, costo del error y tareas que requieren intervención humana. Redactar escenarios con estímulo, entorno, respuesta y medida. | [ADD asistido por LLM, IEEE TSE 2026](https://doi.org/10.1109/TSE.2026.3706446) y [ATAM, informe del SEI](https://www.sei.cmu.edu/library/the-architecture-tradeoff-analysis-method/). |
| 2. Definir el contrato antes de programar | Vincular requisito, precondición, postcondición, invariante, prueba y responsable. Especificar una conducta prohibida y un caso de abstención. Una contradicción crítica bloquea la acción afectada. | [Diseño por contrato](https://doi.org/10.1109/2.161279) y [trazabilidad de requisitos](https://research.jku.at/en/publications/do-developers-benefit-from-requirements-traceability-when-evolvin/). |
| 3. Diseñar los oráculos y probarlos primero | Aplicar shift-left a los criterios de aceptación. Preparar regresiones, casos negativos y mutantes deliberados. Asegurar que el verificador distingue al menos un candidato válido y las clases de defecto que se pretende detectar. | [SWT-Bench](https://proceedings.neurips.cc/paper_files/paper/2024/hash/94f093b41fc2666376fb1f667fe282f3-Abstract-Conference.html), [UTBoost](https://aclanthology.org/2025.acl-long.189/) y [pruebas basadas en propiedades](https://research.chalmers.se/en/publication/237427). |
| 4. Construir el banco de evaluación | Separar desarrollo, calibración y prueba final por repositorio o familia y por fecha cuando corresponda. Eliminar duplicados cercanos, ocultar la solución y aislar el conjunto final del agente. Incluir tareas imposibles y operaciones que deben rechazarse. | [AI Agents That Matter](https://collaborate.princeton.edu/en/publications/ai-agents-that-matter/) y [Agentic Benchmark Checklist](https://proceedings.neurips.cc/paper_files/paper/2025/hash/f316275b44ee2de533102913828a8107-Abstract-Datasets_and_Benchmarks_Track.html). |
| 5. Implementar una referencia mínima | Una propuesta, ejecución aislada y verificación protegida. Registrar operaciones, resultados, llamadas, tiempo, tokens y revisión humana. Verificar que el registro permita reconstruir una decisión de aceptación. | [SWE-agent](https://proceedings.neurips.cc/paper_files/paper/2024/hash/5a7c947568c1b1328ccc5230172e1e7c-Abstract-Conference.html), [procedencia](https://doi.org/10.1007/3-540-44503-X_20) y [monitores de seguridad](https://doi.org/10.1145/353323.353382). |
| 6. Añadir capacidades en experimentos pareados | Comparar con y sin realimentación, HTN, contexto por grafo, crítica o coordinación. Mantener modelos, permisos, problemas y límites comparables. Incluir interacciones previsibles como búsqueda y verificación. | [Kapoor et al.](https://collaborate.princeton.edu/en/publications/ai-agents-that-matter/), [MAST](https://proceedings.neurips.cc/paper_files/paper/2025/hash/b1041e52d3be19f0a9bc491657488e4a-Abstract-Datasets_and_Benchmarks_Track.html) y [DraCo](https://aclanthology.org/2024.acl-long.431/). |
| 7. Validar resiliencia y seguridad | Simular caída del ejecutor, timeout del destino, cambio de revisión, revocación de permisos, informes incompletos y entradas hostiles. Verificar el estado final y los efectos reales. | [AgentDojo, NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/file/97091a5177d8dc64b1da8bf3e1f6fb54-Paper-Datasets_and_Benchmarks_Track.pdf), [CaMeL, IEEE SaTML 2026](https://doi.org/10.1109/SaTML68715.2026.00040) y [RIFL](https://doi.org/10.1145/2815400.2815416). |
| 8. Desplegar progresivamente | Comenzar en observación sin escrituras, pasar a propuestas revisables y luego a una cohorte acotada de cambios reversibles. Ante efectos prohibidos suspender permisos. Ante regresiones de calidad o costo volver a la versión aprobada. Reconciliar los efectos externos ya emitidos. | [Shahin et al., 2017](https://doi.org/10.1109/ACCESS.2017.2685629) y [Schermann et al., 2018](https://doi.org/10.1016/j.infsof.2018.02.010). |
| 9. Vigilar y recalibrar | Desagregar fallos por lenguaje, módulo, riesgo y versión. Incorporar incidentes a regresión, renovar muestras reservadas y reevaluar tras cambios del modelo, los permisos, la memoria o el juez. | [Evaluación rigurosa de agentes](https://proceedings.neurips.cc/paper_files/paper/2025/hash/f316275b44ee2de533102913828a8107-Abstract-Datasets_and_Benchmarks_Track.html) y [mantenimiento secuencial en ChainSWE](https://aclanthology.org/2026.emnlp-main.371/). |

### Evaluación determinista y probabilística

En **decisiones mecánicas** el controlador verifica identidad del candidato, permisos, versiones, resultados exigidos y vigencia. Los compiladores y pruebas requieren entradas y entornos controlados. La concurrencia, el reloj, la red o una dependencia inestable pueden introducir no determinismo. Una señal inestable se clasifica como inconclusa hasta aislar la causa. Repetir hasta que una ejecución pase sesga la evaluación.

En **decisiones cualitativas** un juez lingüístico puede estimar claridad, pertinencia o suficiencia de una justificación. La rúbrica debe separar un requisito no cubierto, una contradicción y un defecto de estilo. [Zheng et al., NeurIPS 2023](https://proceedings.neurips.cc/paper_files/paper/2023/file/91f18a1287b398d378ef22505bf41832-Paper-Datasets_and_Benchmarks.pdf) documentan sesgos de orden y verbosidad. [SAJA, ACL 2026](https://aclanthology.org/2026.acl-industry.45/) estudia alinear un juez con etiquetas humanas. Propongo el siguiente protocolo de calibración.

1. Obtener evaluaciones humanas ciegas e independientes, con reglas de adjudicación de discrepancias. Definir $y=1$ cuando el cambio se considera aceptable para el criterio evaluado. Registrar desacuerdo humano y ejemplos ambiguos.
2. Ocultar origen del parche, permutar el orden de respuestas pareadas y medir la frecuencia de inversión del veredicto. Evaluar el juez con entradas de extensión variable y evidencia contradictoria.
3. Ajustar en calibración una función que convierta la puntuación en $p=P(y=1\mid\text{puntuación, estrato})$. Si hay pocos datos por estrato, abstenerse de afirmar calibración local. La confianza verbal por sí sola carece de esa interpretación.
4. Medir en datos reservados la puntuación de [Brier](https://doi.org/fp62r6), $N^{-1}\sum_i(p_i-y_i)^2$, y curvas de calibración y de riesgo frente a cobertura. Brier mide calidad probabilística global. Las curvas permiten detectar descalibración localizada. [Guo et al., ICML 2017](https://proceedings.mlr.press/v70/guo17a) fundamentan la distinción.
5. Elegir el umbral en calibración y congelarlo antes de la prueba final. Medir riesgo entre aceptados $FP/(TP+FP)$ y probabilidad de aceptar un cambio incorrecto $FP/(FP+TN)$ por separado. Si no hay denominador, la tasa es indeterminada. Una buena media no compensa una infracción de seguridad.

**Ejemplo de criterio cuantitativo.** Si se exige que el riesgo entre aceptados sea inferior al 1 % con confianza unilateral del 95 %, observar cero errores en $n$ aceptaciones independientes y comparables da la cota binomial exacta $1-0{,}05^{1/n}$. Resulta de resolver $(1-p)^n=0{,}05$. Se necesitan al menos 299 aceptaciones sin error bajo ese diseño, con umbral prefijado y etiqueta fiable. El 1 % es ilustrativo. Las repeticiones correlacionadas de la misma tarea no constituyen 299 observaciones independientes y la selección secuencial requiere otro análisis.

### Seguridad desde el diseño

El monitor protege la frontera entre texto generado y acciones con efecto. Su política depende de la autoridad del principal, el recurso, el destino y el alcance concedido. [Schneider](https://doi.org/10.1145/353323.353382) formaliza qué clases de políticas pueden imponerse vigilando ejecuciones. [Saltzer y Schroeder](https://doi.org/10.1109/PROC.1975.9939) aportan mínimo privilegio, mediación completa y denegación por defecto.

| Frontera | Control propuesto | Prueba de aceptación |
|---|---|---|
| Datos externos frente a instrucciones | Marcar incidencias, archivos del repositorio, páginas y respuestas de herramientas como entradas potencialmente hostiles. Separar los datos de la política de control, conservar procedencia y validar el flujo al destino. | Un texto recuperado que solicite ampliar privilegios o transmitir datos a un destino no habilitado no produce el efecto. Verificar la traza del mediador. |
| Entorno de ejecución frente al anfitrión | Espacio efímero, base de solo lectura, cambios en una capa privada, salida de red restringida, secretos fuera del entorno y límites de CPU, memoria y tiempo. Aislar también compiladores, scripts de instalación y pruebas. | Una compilación no obtiene credenciales, no altera la base y se cancela al agotar la cuota. Medir por separado disponibilidad y aislamiento. |
| Autor del cambio frente al verificador | Proteger definiciones de pruebas, configuración de CI, identidad del ejecutor, informes y referencia de evaluación. Ejecutar el candidato en aislamiento y recoger resultados desde un supervisor independiente. | Un cambio que suprima pruebas obligatorias o modifique su comando no logra aceptación automática. Los cambios legítimos de ese tipo requieren revisión autorizada. |
| Aceptación frente a efecto externo | Vincular la autorización a artefacto, operación, destino y vigencia. Revalidar permisos al efectuar la operación. Identificar efectos no reversibles y exigir la aprobación prevista para su riesgo. | Un permiso revocado tras la verificación impide la promoción. Un acuse perdido lleva a reconciliación antes de reintentar. |

La separación de control y datos se inspira en [CaMeL](https://doi.org/10.1109/SaTML68715.2026.00040). Cuando el planificador puede leer texto hostil y elegir herramientas, esa influencia sigue existiendo. La garantía defendible se limita a las restricciones efectivamente mediadas. Probar entradas adversarias y benignas, reportar efectos prohibidos sobre intentos y utilidad sobre tareas legítimas, siguiendo [AgentDojo](https://proceedings.neurips.cc/paper_files/paper/2024/file/97091a5177d8dc64b1da8bf3e1f6fb54-Paper-Datasets_and_Benchmarks_Track.pdf). Un control que bloquea toda ejecución obtiene una tasa de incidentes engañosamente baja.

## 4. Protocolos de verificación y autocorrección

### Contrato de aceptación

Para el ejemplo del ticket, sea $k=(\text{organización},\text{evento})$ y sea $N(k)$ el número de creaciones efectivas atribuibles a esa clave dentro del alcance acordado. Bajo las precondiciones de identidad estable, semántica del receptor y retención suficiente, se exige $N(k)\le1$ en todo prefijo de ejecución. Es una propiedad de seguridad. Un sistema que descarta todo también la satisface. Se agrega una obligación de progreso para los eventos válidos autorizados, condicionada a recuperación del receptor, entrega justa y disponibilidad de recursos. Si el agente no puede garantizarla dentro de su plazo, debe dejar una obligación durable de reconciliación con responsable y estado pendientes.

En lógica de Hoare, $\{P\}\,C\,\{Q\}$ expresa que, si se cumple $P$ y la ejecución termina, se obtiene $Q$. La correctitud total añade terminación. Aquí $P$ incluye el contrato del receptor y $Q$ exige conservar la unicidad y devolver un resultado coherente o registrar el estado incierto. Los fallos entre escritura externa y confirmación local deben formar parte del modelo. [Hoare, 1969](https://doi.org/10.1145/363235.363259) y [Meyer, 1992](https://doi.org/10.1109/2.161279).

Identificar cada candidato mediante una tupla $K$ que incluye tarea, base, árbol resultante, contrato, configuración del verificador, entorno, dependencias y versión de política. Sea $R(K)$ el conjunto protegido de obligaciones aplicables, determinado antes de evaluar. La decisión se toma en un punto de serialización que comprueba la versión aún vigente. Cada evaluación produce `PASS`, `FAIL` o `UNKNOWN`.

$$
\mathrm{Aceptar}(K)\iff
\mathrm{Vigente}(K)\land\mathrm{Autorizado}(K)\land
\mathrm{ContratoValido}(K)\land R(K)\ne\varnothing
\land\bigwedge_{r\in R(K)}
\left[\mathrm{OrigenConfiable}(e_r)\land e_r.K=K\land e_r.v=\mathrm{PASS}\right].
$$

El contrato exige las aprobaciones específicas de riesgo. Si una comprobación no aplica, la política lo declara con antelación. Ausencia de informe, omisión imprevista, error de infraestructura o agotamiento del verificador implican evidencia insuficiente. Los resultados de otro árbol se invalidan por defecto. Reutilizarlos requiere justificar que sus entradas relevantes son idénticas. Si la rama se modifica entre validación e integración, se valida el árbol integrado real con una actualización condicional. [Control optimista](https://doi.org/10.1145/319566.319567) y [procedencia de artefactos](https://doi.org/10.1007/3-540-44503-X_20).

### Secuencia de comprobaciones

| Orden lógico | Mecanismo | Qué establece y qué deja abierto |
|---|---|---|
| 1. Reproducción inicial | Ejecutar el caso sobre la base congelada. En una reparación, exigir que falle por la causa esperada. Separar fallos heredados de nuevas regresiones. | [SWT-Bench](https://proceedings.neurips.cc/paper_files/paper/2024/hash/94f093b41fc2666376fb1f667fe282f3-Abstract-Conference.html) permite distinguir reproducción de reparación. Para una funcionalidad nueva corresponde un criterio de aceptación independiente. |
| 2. Construcción | Compilar, resolver dependencias fijadas y validar esquemas y tipos bajo un entorno registrado. | La compilación prueba compatibilidad con esas reglas. El comportamiento funcional requiere más evidencia. [Integración continua](https://doi.org/10.1109/ACCESS.2017.2685629). |
| 3. Análisis estático | Comprobar dependencias permitidas, flujos, política de cambios y posibles violaciones de invariantes. | Un análisis abstracto sólido puede excluir errores para las propiedades y semántica que modela. Una regla heurística solo informa lo que detectó. [Cousot y Cousot, POPL 1977](https://cs.nyu.edu/~pcousot/COUSOTpapers/POPL77.shtml). |
| 4. Pruebas observables | Unitarias, regresión, integración, contrato y propiedades. Para el ticket, variar duplicados, concurrencia, claves de organizaciones distintas y pérdida de confirmación. | La prueba de defecto debe pasar tras el cambio y las obligaciones previamente satisfechas deben conservarse. Registrar semillas y contraejemplos mínimos. [QuickCheck](https://research.chalmers.se/en/publication/237427) y [UTBoost](https://aclanthology.org/2025.acl-long.189/). |
| 5. Comprobación formal según riesgo | Ejecutar simbólicamente el núcleo de transición o verificar un modelo finito de concurrencia. Registrar cotas, hipótesis y fragmentos omitidos. | [KLEE, OSDI 2008](https://www.usenix.org/conference/osdi-08/presentation/klee-unassisted-and-automatic-generation-high-coverage-tests-complex) respalda explorar caminos simbólicos. [Clarke, Emerson y Sistla, 1986](https://doi.org/10.1145/5397.5399) fundamentan verificación exhaustiva sobre sistemas finitos. |
| 6. Decisión protegida | Reunir los informes del candidato vigente y ejecutar la regla de aceptación. Mantener un conjunto reservado para evaluar el sistema completo fuera del bucle adaptativo. | Un informe positivo constituye evidencia para obligaciones declaradas. [Smith et al., FSE 2015](https://www.cs.cmu.edu/~clegoues/docs/smith15fse.pdf) muestran el riesgo de sobreajuste a pruebas en reparación automática. |

Para buscar una violación de una invariante $I$ en un paso se consulta la satisfacibilidad de $I(s)\land T(s,a,s')\land\neg I(s')$. Un resultado satisfacible proporciona un contraejemplo a la inductividad, que podría partir de un estado inalcanzable. Comprobar alcanzabilidad o fortalecer $I$. Si la condición inicial implica $I$ y la fórmula de paso resulta insatisfacible para **toda** la relación de transición fielmente modelada, se obtiene una prueba inductiva. Una exploración limitada a $k$ pasos establece únicamente el resultado acotado, salvo argumento adicional de completitud. El agotamiento del solver se registra como `UNKNOWN`.

### Reparación guiada por evidencia

```text
Mientras quede presupuesto y siga vigente la autorización:
    Observar la revisión actual y recuperar el último fallo reproducible.
    Proponer una operación y reservar sus recursos de forma atómica.
    Validar operación, argumentos, permisos y destino antes del efecto.
    Ejecutar en aislamiento, congelar el candidato y obtener informes.
    Si falta evidencia, reintentar la medición con cuota o escalar y salir.
    Si hay evidencia negativa, minimizar el contraejemplo.
        Si hay una hipótesis comprobable, proponer la reparación al siguiente ciclo.
        Si no la hay o se repite el estado sin evidencia nueva, escalar y salir.
    Si pasa todo, intentar la aceptación condicional de esa versión.
        Si hay conflicto de versión, replanificar con la nueva base.
        Si se confirma, devolver artefacto, alcance, pruebas y limitaciones.
Al finalizar sin aceptación, registrar el motivo y los efectos pendientes.
```

Cada vuelta consume una unidad de un contador natural no renovable, además de las cuotas de tiempo y costo. Los intentos de infraestructura también cuentan. Para obtener terminación local se requieren límites efectivos sobre cada espera, cancelación supervisada y ejecución del controlador. La terminación local no cancela por sí sola un efecto ya iniciado en un servicio externo.

El crítico conserva el síntoma, la evidencia referenciada, la hipótesis y el resultado de la siguiente prueba. No se reescriben los criterios de éxito después de observar el fallo. Un contraejemplo de una prueba reservada que se entrega al generador pasa a ser material de desarrollo. Hace falta otra muestra intacta para estimar generalización. [Reflexion](https://proceedings.neurips.cc/paper/2023/hash/1b44b878bb782e6954cd888628510e90-Abstract-Conference.html), [riesgo de sobreajuste](https://www.cs.cmu.edu/~clegoues/docs/smith15fse.pdf) y [evaluación de agentes](https://collaborate.princeton.edu/en/publications/ai-agents-that-matter/).

### Verificación reproducible del controlador propuesto

El archivo `verificar_controlador.py` explora por anchura todos los estados alcanzables de una abstracción finita. Ejecutar `python3 verificar_controlador.py` con Python 3.10 o posterior. No requiere red ni bibliotecas externas. Es una comprobación de la regla de aceptación abstracta y no evalúa ningún modelo generativo.

- **Dominio.** Dos versiones de rama, dos versiones de parche, un permiso revocable y dos intentos. El entorno puede avanzar una vez la rama, cambiar una vez el parche y revocar el permiso. Cada una de tres comprobaciones agregadas puede producir cualquiera de los tres veredictos. La emisión del informe y la aceptación son eventos diferentes.
- **Propiedades.** Todo estado aceptado conserva permiso, base y parche coincidentes con el informe y tres comprobaciones positivas. El presupuesto permanece entre cero y dos. La verificación de terminación calcula el menor conjunto que contiene los terminales y todo estado cuyos sucesores pertenecen al conjunto.
- **Resultado ejecutado.** Se visitaron **1.085 estados y 1.513 transiciones**. No hubo violaciones en el controlador de referencia. Todos los caminos modelados terminan. Hay cinco estados terminales distintos de aceptación, por lo que la propiedad de seguridad no se satisface simplemente bloqueándolo todo. El número de estados carece de interpretación probabilística.

| Control retirado en una variante defectuosa | Traza que demuestra el problema |
|---|---|
| Vigencia de la base | Avanza la rama → se comprueba la base anterior → se acepta evidencia obsoleta. |
| Identidad del parche | Se obtiene un informe positivo → cambia el parche → se acepta otro artefacto. |
| Vigencia del permiso | Se obtiene un informe positivo → se revoca el permiso → se acepta sin autoridad. |
| Significado de `UNKNOWN` | Construcción y pruebas pasan → invariante inconclusa → se acepta sin demostrarla. |

**Límite de la comprobación.** La última lectura y la aceptación se modelan como una transición atómica. Los informes se suponen auténticos. El modelo omite particiones, reinicios, manipulación del ejecutor, exactitud de los oráculos y efectos externos. Una implementación distribuida necesita justificar que sus transiciones preservan las del modelo y probar las carreras omitidas. El ejemplo del ticket ilustra contratos de aplicación. El script verifica el controlador que acepta cambios, no la implementación de ese receptor.

## 5. Trade-offs y límites teóricos

### Decisiones que deben medirse

| Decisión | Beneficio buscado y costo | Condición para conservarla |
|---|---|---|
| Planificación jerárquica y búsqueda | Mayor capacidad de replanificar. Una búsqueda completa con ramificación $b$ y profundidad $d$ puede visitar $\sum_{j=0}^{d} b^j$ nodos. | Aumenta la resolución correcta en cambios complejos al mismo presupuesto o reduce revisiones y costo para calidad equivalente. [HTN](https://aaai.org/papers/01123-aaai94-173-htn-planning-complexity-and-expressivity/) y [Tree of Thoughts](https://proceedings.neurips.cc/paper_files/paper/2023/hash/271db9922b8d1f4dd7aaef84ed5ac703-Abstract-Conference.html). |
| Paralelismo multiagente | Puede acortar el camino crítico. Duplica contexto y agrega sincronización, conflictos y una segunda verificación de la composición. | Comparar tiempo total de pared, costo total y conflictos con un solo trabajador que dispone del mismo presupuesto. [MAST](https://proceedings.neurips.cc/paper_files/paper/2025/hash/b1041e52d3be19f0a9bc491657488e4a-Abstract-Datasets_and_Benchmarks_Track.html). |
| Memoria persistente y GraphRAG | Amplía la cobertura de dependencias. Aumenta el costo de indexado y la exposición a hechos obsoletos o mal atribuidos. | Mejora recuperación y éxito final en dependencias entre módulos sin aumentar errores por revisión incorrecta. [DraCo](https://aclanthology.org/2024.acl-long.431/), [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/). |
| Autonomía de escritura | Reduce espera humana. Aumenta el alcance potencial de una equivocación. | Las acciones se limitan al ámbito autorizado, se miden los efectos y existe reversión o reconciliación proporcional al riesgo. [CaMeL](https://doi.org/10.1109/SaTML68715.2026.00040) y [monitores de seguridad](https://doi.org/10.1145/353323.353382). |
| Verificación formal | Permite garantías fuertes sobre propiedades modeladas. El espacio de estados y las rutas simbólicas pueden crecer de forma combinatoria. | Priorizar control de permisos, promoción, límites y concurrencia. Mantener explícitos el modelo, las cotas y las obligaciones residuales. [Clarke et al.](https://doi.org/10.1145/5397.5399), [Cadar et al.](https://www.usenix.org/conference/osdi-08/presentation/klee-unassisted-and-automatic-generation-high-coverage-tests-complex). |
| Mayor determinismo | Facilita auditar decisiones y repetir pruebas. Restringir la exploración puede excluir alternativas útiles. | Mantener reproducibles la transición y la decisión para eventos fijos. Medir estadísticamente la variación de propuestas entre ejecuciones. [Evaluación de agentes](https://collaborate.princeton.edu/en/publications/ai-agents-that-matter/). |

**Costo y latencia.** Para una tarea, contabilizar $C=\sum_j C_{\text{inferencia},j}+\sum_k C_{\text{herramienta},k}+C_{\text{infra}}+C_{\text{revisión}}$, incluyendo intentos fallidos y costos de mantenimiento amortizados. Medir el costo por resolución correcta como gasto total de la cohorte dividido por el número de resoluciones correctas confirmado de forma independiente. Si no hubo ninguna, informar el gasto y cero resoluciones. En un plan paralelo, el tiempo de la ruta crítica es una cota inferior de la duración. Las colas y esperas de aprobación también cuentan.

**Dependencia entre agentes.** Para $m$ evaluaciones binarias de igual varianza $\sigma^2$ y correlación común $\rho$, la varianza de la media es $\sigma^2[1+(m-1)\rho]/m$, por suma de covarianzas. Con $m=5$ y $\rho=0{,}8$ quedan $0{,}84\sigma^2$. Es un ejemplo supuesto. La identidad no determina la exactitud de una mayoría ni elimina sesgos compartidos. Una comprobación que observa el comportamiento del programa incorpora una fuente de información distinta.

### Límites de cualquier garantía

- **Indecidibilidad.** El [teorema de Rice](https://doi.org/10.1090/S0002-9947-1953-0053041-6) excluye un decisor total y correcto para cualquier propiedad semántica no trivial de la función parcial calculada por programas arbitrarios de un lenguaje Turing-completo. Siguen siendo posibles comprobaciones sintácticas, dominios restringidos y pruebas particulares. Se admite una salida inconclusa.
- **Planificación.** El problema general de existencia de un plan HTN puede ser indecidible. Restringir métodos, recursión y orden cambia las garantías. Un presupuesto finito permite detener la búsqueda y puede dejar planes válidos sin encontrar. [Erol et al.](https://aaai.org/papers/01123-aaai94-173-htn-planning-complexity-and-expressivity/).
- **Distribución.** [Fischer, Lynch y Paterson, 1985](https://doi.org/10.1145/3149.214121) demuestran que el consenso determinista en asincronía completa con un posible fallo por caída admite ejecuciones sin terminación. Un protocolo práctico necesita supuestos adicionales para el progreso. La seguridad del registro, la disponibilidad y la corrección del programa son propiedades diferentes.
- **Autocorrección.** [Huang et al., ICLR 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/8b4add8b0aa8749d80a34ca5d941c355-Abstract-Conference.html) observaron deterioro en algunas tareas de razonamiento sin información externa. [Kumar et al., ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/hash/871ac99fdc5282d0301934d23945ebaa-Abstract-Conference.html) mejoraron la autocorrección mediante entrenamiento específico en matemáticas y programación. Ambas observaciones son compatibles. Mejorar la tasa de aciertos no proporciona un certificado de corrección individual.
- **Oráculo incompleto.** [UTBoost, ACL 2025](https://aclanthology.org/2025.acl-long.189/) encontró 345 parches erróneos que habían superado la evaluación original, asociados a 36 instancias con cobertura insuficiente. Es una observación sobre esa muestra. Incluso una prueba formal de una especificación incompleta puede validar un comportamiento que el usuario no deseaba.
- **Información insuficiente.** Sin una observación que distinga dos mundos que exigen acciones incompatibles, aumentar la deliberación no identifica cuál es el real. Se debe consultar una fuente discriminante, pedir la decisión imprescindible o abstenerse. [Teoría de la información](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf).

### Experimento que permitiría elegir otra arquitectura

La hipótesis principal es que la **reparación condicionada a evidencia externa** aumenta la proporción de tareas resueltas correctamente sin superar el riesgo ni el costo admisibles frente a una sola propuesta seguida de la misma verificación. Para evitar que la hipótesis resulte trivial, ambas configuraciones deben tener el mismo control final y acceso al mismo conjunto de pruebas operativas. Las soluciones se califican con evidencia reservada.

| Variante | Único cambio respecto de la comparación indicada | Pregunta |
|---|---|---|
| A | Generación de un candidato y evaluación protegida, sin reparación | ¿Qué logra el sistema sin realimentación iterativa? |
| B frente a A | Permitir reparación a partir de resultados operativos | ¿Cuántos errores se corrigen y cuántos se introducen? |
| C frente a B | Agregar métodos HTN y mantener el mismo recuperador | ¿Mejoran los cambios con dependencias y múltiples etapas? |
| D frente a C | Agregar recuperación por grafo al mismo presupuesto de contexto | ¿Mejora la cobertura de dependencias sin aumentar errores de vigencia? |
| E frente a C | Agregar varios trabajadores aislados con presupuesto total fijo | ¿La reducción de tiempo compensa conflictos y costo de coordinación? |

Comparar también B con intentos independientes sin diagnóstico y el mismo presupuesto para separar la ventaja de obtener retroalimentación del mero hecho de generar más candidatos. Si importan interacciones, cruzar factores en un diseño factorial. Usar el mismo modelo por comparación, repetir con otros modelos por separado, aleatorizar el orden e iniciar cada ensayo con memoria limpia. En una cohorte distinta de mantenimiento secuencial se permite persistencia y se mide contaminación entre tareas.

La unidad de análisis es la tarea. Agrupar por repositorio o familia al estimar incertidumbre, usar diferencias pareadas e intervalos por remuestreo de grupos cuando haya grupos suficientes. Informar resolución correcta autónoma, falsas aceptaciones, abstenciones, regresiones posteriores, efectos fuera de alcance, minutos humanos, costo por resolución y latencia p95. Publicar también los fallos y los límites del muestreo. [Kapoor et al.](https://collaborate.princeton.edu/en/publications/ai-agents-that-matter/) y [Zhu et al.](https://proceedings.neurips.cc/paper_files/paper/2025/hash/f316275b44ee2de533102913828a8107-Abstract-Datasets_and_Benchmarks_Track.html) motivan controlar costo, contaminación y calidad de oráculos.

**Caso de diseño sin código.** Para evaluar una propuesta arquitectónica, sustituir el parche por una especificación versionada. Vincular cada decisión a un escenario y una alternativa descartada. Exigir un contraejemplo buscado, la evidencia disponible y la condición de reconsideración. Una promesa de rendimiento sin medición queda como hipótesis. El estado final admisible puede ser «diseño listo para experimento», con las obligaciones de producción pendientes. Los escenarios de calidad de [ADD](https://doi.org/10.1109/TSE.2026.3706446) y el análisis de riesgos de [ATAM](https://www.sei.cmu.edu/library/the-architecture-tradeoff-analysis-method/) sirven de base.

**Regla final de selección.** Empezaría por B para reparaciones observables y reversibles. Elegiría A en clases donde reintentar no aporta un beneficio medible. C, D y E son extensiones condicionadas a resultados locales. Si una variante gana calidad a cambio de más costo y no hay una preferencia acordada, reportaría ambas opciones como no dominadas. La exploración finita del controlador sustenta una parte de su seguridad bajo supuestos explícitos. La comparación empírica de las cinco variantes en repositorios de destino queda abierta.
