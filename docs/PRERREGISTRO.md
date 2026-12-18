# Prerregistro de las pruebas de estrés (2023-2024) y final (2025)

Escrito el 2026-12-18, después de la v0.3.0 y **antes** de pronosticar cualquier semana de 2023, 2024 o 2025. Completa `docs/DECISIONES.md` y `docs/CONTRATO.md`.

## Modelo congelado

- **Modelo principal: LightGBM global sin índices de El Niño** (`Configuracion("lgbm_sin_enso", con_enso=False)` en `src/dengue/modelo.py`), con los hiperparámetros de la v0.3.0.
- Motivo: en 2015-2022 la versión con El Niño frente a la versión sin El Niño dio un WIS relativo de 1,025 (IC 95 % 0,997-1,044). El intervalo incluye 1, así que por la regla de empate se elige el modelo más simple.
- La versión con El Niño se reporta solo como secundaria.
- No se ajustan más hiperparámetros, variables ni modelos. Cualquier cambio posterior a ver 2023-2024 o 2025 se rotula como **exploratorio** y no reemplaza estos resultados.

Huella SHA-256 del código: `03886d28e8a2985f7299aa378b0284acd28003ec187337cbb501bfc906f87490`

La huella cubre `arnes.py`, `enso.py`, `evaluacion.py`, `lineas_base.py`, `modelo.py` y `uv.lock` (`src/dengue/sello.py`). Los scripts de las pruebas se niegan a correr si el código no coincide con esta huella.

## Prueba de estrés 2023-2024

- Orígenes cuyas 4 semanas objetivo caen en 2023-2024. Escenario central de retraso. Referencia: persistencia.
- **Criterio de fallo, fijado antes de ejecutar:** el modelo falla si la cobertura agregada de su intervalo del 80 % es menor que 60 %, o si su WIS relativo a la persistencia (estimación puntual) es mayor que 1,10.
- Se reportan también la persistencia, las demás líneas base y el modelo con El Niño.
- Se ejecuta una sola vez (`scripts/prueba_unica.py estres`). El resultado se publica tal cual, pase o falle.

## Prueba final 2025

- Orígenes cuyas 4 semanas objetivo caen en 2025, después de la prueba de estrés. Mismo escenario, mismas métricas y el mismo criterio de fallo.
- Se ejecuta una sola vez (`scripts/prueba_unica.py final`), con el commit y la huella anotados en el resultado.
- Las últimas 8 semanas de 2025 son provisionales (pueden faltar notificaciones tardías). Se reporta también el resultado sin ellas.

## Redacción

- Un intervalo de confianza que incluye 1 se describe como "no se detecta diferencia" y se indica qué margen no descarta. No se dice "empata" ni "es equivalente".
- Todas las conclusiones dependen de los supuestos de retraso de notificación (`docs/CONTRATO.md`, sección 1).
