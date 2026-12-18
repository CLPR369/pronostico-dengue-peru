# Cambios

## 0.1.0 (diciembre de 2026): auditoría de datos

- Lectura y limpieza del CSV de vigilancia de dengue 2000-2025 (CDC-MINSA), versión del portal del 21 de octubre de 2026, fijada con SHA-256.
- Reparación de la Ñ dañada en nombres geográficos, edades imposibles y semanas 53 en años de 52 semanas.
- Calendario epidemiológico (semanas de domingo a sábado, 52 o 53 por año).
- Tabla departamento × semana con ceros explícitos; columnas de detalle ocultas si tienen entre 1 y 4 casos.
- Diccionario de datos generado con código (`docs/DATOS.md`) y decisiones fijadas antes de modelar (`docs/DECISIONES.md`).
- 26 pruebas con datos sintéticos y con la tabla publicada; CI con ruff y pytest.
