## Alcance

Trabajar en el proyecto local de práctica. Agregar únicamente un módulo inventory.py y su test test_inventory.py con biblioteca estándar. Procesar registros ficticios en memoria, sin red ni escritura persistente. Detectar altas y bajas entre dos snapshots completos. Un lote incompleto no puede provocar altas falsas al reintentar.

## Decisión

Comparar claves estables (fuente, identificador). Conservar el último snapshot válido si la fuente marca un lote parcial y reportar que la vista queda desactualizada. Una diferencia directa sin verificar completitud elimina registros por error. Un log durable agregaría operaciones innecesarias para este experimento de un solo escritor. Rechazar identificadores duplicados contradictorios. No inferir completitud por cantidad de filas.

## Verificación

Con A y B al inicio, procesar solo A como parcial y después A y B como completo. Esperar cero bajas y cero altas. Reordenar entradas no cambia el resultado. Un lote completo A y C debe quitar B y agregar C. Probar vacío completo, vacío parcial y conflicto de identidad. Ejecutar únicamente pruebas unitarias locales con Python y revisar los dos archivos.

## Riesgos

El atributo de completitud lo aporta una fuente sintética de confianza. Una fuente que miente queda fuera del contrato y bloquea extender este piloto. Sin credenciales ni servicios. Detenerse al exceder dos correcciones o requerir persistencia. Para revertir, descartar solo los dos archivos nuevos tras revisión humana.
