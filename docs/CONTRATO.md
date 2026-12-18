# Contrato de información y evaluación

Escrito en la v0.2.0, antes de programar el sistema de evaluación. Completa `docs/DECISIONES.md`. Los cambios posteriores se anotan al final con fecha y motivo.

## 1. Qué ve un pronóstico en cada semana de origen

La semana registrada es la de inicio de síntomas: en tiempo real, las semanas recientes llegan incompletas porque los casos se notifican días o semanas después. El archivo no trae fecha de notificación ni versiones anteriores, así que **no se puede reconstruir lo que se sabía en cada fecha**. Se aproxima con dos mecanismos, cuyos parámetros son **supuestos, no estimados**:

1. **Embargo de *d* semanas.** En el origen *t* solo se ven las semanas hasta *t − d*. Se pronostican igualmente las semanas *t+1* a *t+4*.
2. **Semanas incompletas.** Las 3 semanas visibles más recientes se reducen al azar (muestreo binomial de cada caso) con una completitud supuesta.

| Escenario | Embargo *d* | Completitud de *t−d*, *t−d−1*, *t−d−2* |
|---|---|---|
| Sin retraso (cota optimista, no realista) | 0 | 100 %, 100 %, 100 % |
| Optimista | 1 | 80 %, 95 %, 99 % |
| **Central (principal)** | 2 | 60 %, 85 %, 95 % |
| Pesimista | 3 | 40 %, 70 %, 90 % |

- Todos los modelos y líneas base reciben **la misma vista** en cada origen (misma semilla).
- Solo se usan datos desde la semana 1 de 2010.
- El valor real contra el que se evalúa es el del archivo final.

## 2. Líneas base

Pronóstico puntual en el origen *t* para la semana *t+h*, con la vista anterior:

| Línea base | Pronóstico puntual |
|---|---|
| Persistencia | último valor visible |
| Media móvil | promedio de las 4 últimas semanas visibles |
| Ingenuo estacional | valor de la semana *t+h−52* |
| Climatología | (distribución completa, ver abajo) |

**Intervalos.** Para persistencia, media móvil e ingenuo estacional, los 23 cuantiles salen de los errores pasados del mismo departamento y horizonte, en escala log(casos + 1). Solo cuentan los errores cuya semana objetivo ya era visible en el origen (*s + h ≤ t − d*), desde los orígenes de 2011.

**Climatología:** cuantiles de log(casos + 1) de las semanas *t+h−52k ± 2* de los años anteriores visibles, desde 2010.

## 3. Línea base de referencia

Regla fijada antes de ver resultados: la referencia es **la línea base con menor WIS promedio (escala log) en el periodo de desarrollo 2015-2022, escenario central, sobre todos los departamentos y horizontes**. Se elige una sola vez en la v0.2.0 y queda fija para las versiones siguientes.

## 4. Métricas e incertidumbre

- WIS con 23 cuantiles sobre log(casos + 1), por departamento, horizonte y año.
- WIS relativo = WIS medio del método / WIS medio de la referencia, por departamento. Se agrega con media geométrica entre los 18 departamentos.
- **Intervalo de confianza del 95 %** por bootstrap de bloques móviles de 13 semanas de origen (1 000 réplicas), con los mismos bloques para todos los departamentos para respetar su correlación.
- **Regla de empate:** si el intervalo del WIS relativo incluye 1, el resultado es un empate con la referencia.
- Cobertura empírica de los intervalos del 50 %, 80 % y 95 %.

## 5. Periodos

- Orígenes de **desarrollo**: todas las semanas cuyas 4 semanas objetivo caen dentro de 2015-2022 (414 orígenes).
- **2023-2024** se evalúa una sola vez con el modelo ya elegido (v0.4.0).
- **2025 sellado:** el código de evaluación se niega a pronosticar 2025 salvo con una opción explícita, que solo se usará en la v0.4.0. El commit de la v0.2.0 fija con fecha el código y esta configuración.
- Transparencia: durante la auditoría de la v0.1.0 se vieron los totales semanales nacionales de 2025. Ningún modelo ni línea base se ha evaluado en 2025.

## 6. Filas repetidas

Las líneas base se evalúan también con la serie sin filas idénticas (`casos_sin_repetidos`), solo en el escenario central, para medir cuánto cambia el resultado. La sensibilidad completa del modelo va en la v0.4.0.

## Cambios posteriores

**2026-12-17 (v0.3.0, antes de entrenar el modelo).** Índices de El Niño:
- El servidor del Centro de Predicción Climática de la NOAA (donde se publica el ONI) no respondió desde la máquina de trabajo. Se usan los índices de temperatura superficial del mar ERSSTv5 que publica NOAA NCEI, que son la misma base de datos del ONI, y se calcula el ONI con su misma fórmula (anomalía, promedio de 3 meses). Las anomalías usan la climatología de 1981-2010, anterior a todo el periodo evaluado.
- Además de Niño 3.4 (base del ONI) se agrega **Niño 1+2**, la región frente a la costa norte del Perú, base del índice costero (ICEN) que usa el ENFEN. Motivo: los brotes de 2017 y 2023 coincidieron con El Niño costero, que el ONI no captura bien.
- Se mantiene el rezago de 2 meses y la comparación con y sin estos índices.
