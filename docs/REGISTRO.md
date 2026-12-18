# Registro de configuraciones probadas

Cada configuración evaluada en el periodo de desarrollo (2015-2022) queda anotada aquí, aunque no se use, para que el número de intentos sea visible.

| Fecha | Versión | Configuración | Escenario | WIS relativo a persistencia (IC 95 %) | Nota |
|---|---|---|---|---|---|
| 2026-12-17 | v0.3.0 | LightGBM global, 300 árboles, 15 hojas, tasa 0,05, objetivo = corrección logarítmica a la persistencia, con Niño 3.4 y Niño 1+2 | central | 1,000 (0,950-1,057) | Configuración principal, definida antes de evaluar |
| 2026-12-17 | v0.3.0 | Igual, sin índices de El Niño (ablación) | central | 0,975 (0,924-1,040) | Ablación prevista en el contrato |
| 2026-12-18 | v0.4.0 | Sin cambios: se congela LightGBM sin El Niño (regla de empate) | cuatro escenarios | 0,975 (0,924-1,040) en el central | Diagnósticos sin reajuste; ver `reports/evaluacion_v04.json` |

Hiperparámetros sin ajustar: son valores habituales fijados antes de la primera corrida.
