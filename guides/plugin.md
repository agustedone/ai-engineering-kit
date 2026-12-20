## Plugin para dos clientes

Justificá por qué agrupar una o más capacidades. Aislá la lógica común de los manifiestos de cada host según Parnas. Empezá con un paquete textual sin red, servidores, hooks, credenciales ni instalación automática. Si necesitás integraciones nuevas, presentá otro diseño de permisos. Identificá alcance, versiones soportadas y cómo deshabilitar cada capacidad.

Perfil dual mínimo del kit. En la raíz del paquete generá plugin.json con $schema igual a https://agent-plugins.org/schemas/1.0.0/plugin.schema.json, name en minúsculas y guiones, version x.y.z y description. En .claude-plugin/plugin.json repetí los tres últimos campos. Compartí skills/<nombre>/SKILL.md. Cada frontmatter entre líneas de tres guiones contiene solo name sin comillas igual al directorio y description en una línea como string JSON con comillas dobles, en ese orden. Cuerpo con entradas, límites, errores, acciones y salida.

Definí dos activaciones correctas y dos negativas por capacidad, caso incompleto, datos hostiles, conflictos de nombres y prueba de desactivación. Verificá cada cliente por separado en un entorno descartable, sujeto a permiso. Un manifiesto que parsea no demuestra carga, selección, seguridad ni utilidad. No publiques ni registres el paquete.
