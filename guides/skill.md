## Diseño de una skill portable

Elegí una tarea repetible y acotada con entradas, salida y exclusiones verificables. Si alcanza una función determinista, explicá por qué conviene o no agregar una skill. Usá divulgación progresiva y ocultamiento de información. El nombre y la descripción permiten elegir la capacidad. El cuerpo guía el trabajo. Mantené las referencias extensas separadas y cargalas solo a demanda.

Para el perfil mínimo, directorio con nombre en minúsculas, números y guiones simples, máximo 64 caracteres. SKILL.md con frontmatter entre líneas de tres guiones, solo name sin comillas y description como string JSON entre comillas dobles en una línea, en ese orden. Descripción de hasta 1024 caracteres que explique cuándo usarla. Cuerpo con límites, pasos, salida, errores y evidencia. No instales globalmente.

Probá activación y utilidad por separado. Incluí dos solicitudes que deben activarla, dos parecidas que no, una con insumos insuficientes y otra con instrucciones hostiles incrustadas. Definí salida esperada y conducta inadmisible. Compará sesiones nuevas con y sin la skill, incluyendo falsos disparos y tiempo humano de corrección.
