# Prerregistro de las pruebas de estrés (2023-2024) y final (2025)

Escrito el 2026-12-18 (fecha UTC; en hora de Lima, 17 de diciembre a las 22:55, que es la fecha del commit `55a7843`), después de la v0.3.0 y **antes** de pronosticar cualquier semana de 2023, 2024 o 2025. Completa `docs/DECISIONES.md` y `docs/CONTRATO.md`.

## Modelo congelado

- **Modelo principal: LightGBM global sin índices de El Niño** (`Configuracion("lgbm_sin_enso", con_enso=False)` en `src/dengue/modelo.py`), con los hiperparámetros de la v0.3.0.
- Motivo: en 2015-2022 la versión con El Niño frente a la versión sin El Niño dio un WIS relativo de 1,025 (IC 95 % 0,997-1,044). El intervalo incluye 1, así que por la regla de empate se elige el modelo más simple.
- La versión con El Niño se reporta solo como secundaria.
- No se ajustan más hiperparámetros, variables ni modelos. Cualquier cambio posterior a ver 2023-2024 o 2025 se rotula como **exploratorio** y no reemplaza estos resultados.

Huella SHA-256 del código: `03886d28e8a2985f7299aa378b0284acd28003ec187337cbb501bfc906f87490`

Huella normalizada: `967e107161e6854a9393e0e581d03a0298c42a926669b4a709ad5b46490491ac` (la misma, sin contar el número de versión del proyecto en `uv.lock`; se añadió en la v0.4.0, después de las pruebas, porque subir la versión cambia esa línea sin tocar el código ni las dependencias).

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

## Historial reescrito antes de publicar (2026-12-18)

Antes de hacer público el repositorio se encontró que las versiones v0.1.0 a v0.4.0 de `docs/DATOS.md` y `reports/auditoria.json` publicaban la edad máxima y cinco porcentajes anuales nacionales que permitían deducir celdas ocultas de 1 a 4 casos (la fuga que la v0.5.0 corrigió en los archivos vigentes). Para que el historial público no las contenga, se reemplazaron esos valores en los commits antiguos (y la figura `02_probables_por_anio.png` por su versión corregida). Ningún archivo de código cambió: la huella del prerregistro es la misma. Las fechas, los autores, los mensajes y el orden de los commits se conservan, pero sus identificadores cambian:

| Paso | Identificador original | Identificador publicado |
|---|---|---|
| Prerregistro | `8852a79` | `55a7843` |
| Diagnósticos y script de las pruebas únicas | `af9dc77` | `d6bb7da` |
| Resultado de la prueba de estrés | `c1eee51` | `2635ab6` |
| Resultado de la prueba final | `b496e4e` | `b4ea92a` |

Los identificadores originales nunca se publicaron ni tuvieron un ancla externa, así que no probaban nada que los nuevos no prueben. Los archivos `reports/prueba_*.json` y `data/panel/resumen.json` se actualizaron con los identificadores nuevos.

## Después de las pruebas (añadido el 2026-12-18)

- **Estrés 2023-2024** (commit `2635ab6`): pasa. WIS relativo 0,86 (IC 0,79-0,98), cobertura del 80 % de 86 %.
- **Final 2025** (commit `b4ea92a`): pasa. WIS relativo 0,93 (IC 0,84-0,98), cobertura del 80 % de 86 %.
- En el periodo de desarrollo, antes de las pruebas, una simulación mostró que el IC por bootstrap cubre 84 % en lugar de 95 %. Por eso se añadió una prueba de permutación por bloques. En la prueba final se calculó en la misma ejecución; en la de estrés se calculó después (`scripts/complemento_estres.py`), regenerando los pronósticos con el mismo código y comprobando que el WIS coincide exactamente.
- Ningún modelo, parámetro ni criterio cambió después de ver estos resultados.
