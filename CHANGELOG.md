# Cambios

## 0.4.0 (diciembre de 2026): evaluación completa

- Prerregistro (`docs/PRERREGISTRO.md`) antes de mirar 2023-2025: modelo congelado (LightGBM sin El Niño, por la regla de empate), criterio de fallo y huella del código. Las pruebas se niegan a correr si el código cambió o si ya se ejecutaron.
- Prueba de estrés con los brotes de 2023-2024: pasa, WIS relativo 0,86 (IC 0,79-0,98; permutación p = 0,06).
- Prueba final 2025: pasa, WIS relativo 0,93 (IC 0,84-0,98; permutación p = 0,25); en número de casos, 1,13.
- Calibración: histograma PIT y cobertura por horizonte y por departamento.
- Validez del IC: el bootstrap por bloques cubre 84 % en lugar de 95 %; se añade una prueba de permutación por bloques.
- Escenarios de retraso con el modelo, filas repetidas, semanas altas (precisión promedio), WIS en número de casos.
- Índice de El Niño validado contra el ONI oficial de NOAA (correlación 0,99) y diagnóstico de la importancia del departamento.
- `docs/CIFRAS.md` generado por código y prueba que compara el README con `reports/*.json`.
- Redacción: "no se detecta diferencia" en lugar de "empata".

## 0.3.0 (diciembre de 2026): primer modelo

- Modelo LightGBM global por horizonte que aprende la corrección logarítmica a la persistencia; se entrena con la misma vista retrasada que usan las líneas base y se reentrena cada año.
- Intervalos de 23 cuantiles a partir de los errores fuera de muestra pasados.
- Índices Niño 3.4 y Niño 1+2 calculados como el ONI desde ERSSTv5 (NOAA NCEI), con 2 meses de rezago.
- Ablación con y sin El Niño, prueba de Diebold-Mariano, resultados por año y por departamento, importancia de variables.
- Resultado: empate con la persistencia (WIS relativo 1,00; IC 0,95-1,06). El Niño no mejora el pronóstico a 1-4 semanas.
- Registro de configuraciones probadas (`docs/REGISTRO.md`).

## 0.2.0 (diciembre de 2026): líneas base y sistema de evaluación

- Contrato de información (`docs/CONTRATO.md`), escrito antes del código: qué ve cada pronóstico en cada semana de origen, regla de la línea base de referencia, métricas, intervalos de confianza y sellado de 2025.
- Retraso de notificación simulado con embargo de semanas recientes y semanas incompletas, en cuatro escenarios.
- Cuatro líneas base con 23 cuantiles: persistencia, media móvil, ingenuo estacional y climatología. Los intervalos salen de los errores pasados, sin mirar el periodo evaluado.
- WIS en escala log, WIS relativo con bootstrap por bloques de 13 semanas y regla de empate; cobertura de intervalos; resultados por año y departamento.
- Referencia fijada: persistencia. Análisis con y sin filas repetidas.
- La tabla publicada incluye `casos_sin_repetidos`; confirmados y probables se ocultan juntos para que una celda pequeña no se deduzca restando del total.

## 0.1.0 (diciembre de 2026): auditoría de datos

- Lectura y limpieza del CSV de vigilancia de dengue 2000-2025 (CDC-MINSA), versión del portal del 21 de octubre de 2026, fijada con SHA-256.
- Reparación de la Ñ dañada en nombres geográficos, edades imposibles y semanas 53 en años de 52 semanas.
- Calendario epidemiológico (semanas de domingo a sábado, 52 o 53 por año).
- Tabla departamento × semana con ceros explícitos; columnas de detalle ocultas si tienen entre 1 y 4 casos.
- Diccionario de datos generado con código (`docs/DATOS.md`) y decisiones fijadas antes de modelar (`docs/DECISIONES.md`).
- 26 pruebas con datos sintéticos y con la tabla publicada; CI con ruff y pytest.
