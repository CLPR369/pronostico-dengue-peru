# Pronóstico semanal de dengue por departamento en el Perú

**Estado: evaluación completa (v0.4.0).** Falta el dashboard interactivo.

¿Puede un modelo de aprendizaje automático pronosticar mejor que una regla simple los casos de dengue que se notificarán en las próximas 1 a 4 semanas en 18 departamentos del Perú? Este proyecto responde con una validación retrospectiva honesta: cada semana de 2015 a 2025 se simula usando solo los datos que habrían estado disponibles en ese momento, con el modelo y los criterios de éxito fijados antes de mirar los años de prueba.

> Se pronostican **casos notificados** (por semana de inicio de síntomas), no la incidencia real: el dengue tiene subregistro y retraso de notificación. Es un ejercicio retrospectivo con datos abiertos, no un sistema de alerta ni un producto oficial del Ministerio de Salud, y no sirve para decidir intervenciones.

![El modelo frente a la persistencia en las tres evaluaciones](reports/figures/12_tres_evaluaciones.png)

## Resultado

La regla a superar es la **persistencia**: "la próxima semana habrá tantos casos como la última semana conocida". Fue la mejor de cuatro líneas base. El modelo es un LightGBM global que aprende a corregirla con las semanas previas, la estación y el total nacional. Se evaluó en tres periodos, y los dos últimos se ejecutaron una sola vez:

| Periodo | Semanas de origen | WIS relativo a persistencia (IC 95 %) | Prueba de permutación | Cobertura del intervalo 80 % |
|---|---|---|---|---|
| Desarrollo 2015-2022 | 414 | 0,98 (0,92-1,04) | p = 0,48 | 79 % |
| Estrés: brotes 2023-2024 | 101 | 0,86 (0,79-0,98) | p = 0,06 | 86 % |
| Final 2025 | 50 | 0,93 (0,84-0,98) | p = 0,25 | 86 % |

Un WIS relativo menor que 1 significa menos error que la persistencia.

- **En 2015-2022 no se detecta diferencia** entre el modelo y la persistencia. El intervalo no descarta que el modelo sea 8 % mejor ni que sea 4 % peor.
- **En los brotes de 2023-2024 el modelo tuvo 14 % menos error**, pero la evidencia es moderada: el intervalo excluye 1, la prueba de permutación no (p = 0,06). Sus intervalos del 80 % acertaron el 86 % de las veces, frente al 82 % de la persistencia.
- **En 2025 también tuvo menos error en escala logarítmica**, 0,93 (0,84-0,98), sin significancia por permutación (p = 0,25, con un solo año). Sin las 8 últimas semanas, que pueden tener notificaciones tardías pendientes, el resultado es parecido: 0,94 (0,83-0,98). En número de casos (escala natural) fue peor: 1,13. La escala logarítmica pesa por igual los errores relativos de semanas bajas y altas; la natural la dominan las semanas con más casos.
- **El modelo pasó el criterio de fallo fijado antes de las pruebas** (cobertura del 80 % no menor que 60 % y WIS relativo no mayor que 1,10) en los dos periodos ([docs/PRERREGISTRO.md](docs/PRERREGISTRO.md)).
- **Conclusión:** el modelo nunca fue peor que la persistencia en la métrica principal y ganó algo en años de brote, pero la ventaja no es lo bastante grande ni estable para afirmar que la supera. La persistencia sigue siendo una referencia difícil de batir a 1-4 semanas.

### Por qué los intervalos de confianza se leen con cautela

Los intervalos se obtienen remuestreando bloques de 13 semanas. Una simulación con métodos intercambiables mostró que el intervalo "del 95 %" contiene el valor verdadero solo el 84 % de las veces: con 8 años de datos y pocos brotes hay menos información de la que parece. Por eso se añadió una prueba de permutación por bloques, que es exacta bajo la hipótesis de igualdad, y se reporta junto al intervalo.

## Lo que mostró la evaluación

- **El Niño no mejora el pronóstico a 1-4 semanas.** Con los índices Niño 3.4 y Niño 1+2, el error frente al modelo sin ellos fue 1,02 (1,00-1,04) en desarrollo (permutación p = 0,10). En desarrollo, el modelo con El Niño obtuvo 1,00 (0,95-1,06) frente a la persistencia. Por la regla de empate fijada de antemano se eligió el modelo más simple, sin El Niño. En las pruebas, la versión con El Niño obtuvo 0,87 (0,80-0,99) en 2023-2024 y 0,96 (0,87-1,01) en 2025. Esto no dice que El Niño no influya en el dengue; dice que, a este horizonte, su efecto ya está en los casos recientes.
- **Los intervalos están bien calibrados en conjunto.** La cobertura del 80 % fue de 79 % en desarrollo y se mantiene en los cuatro horizontes. El 53 % de los valores observados cae en la mitad inferior del pronóstico: el modelo tiende a sobreestimar un poco. En los departamentos donde el dengue llegó hace poco, los intervalos son demasiado estrechos: cobertura de 58 % en Ica y 64 % en Ayacucho.
- **Semanas altas.** Para detectar las semanas por encima del percentil 90 histórico de cada departamento (22 % de las semanas evaluadas), la precisión promedio del modelo fue 0,80 y la de la persistencia 0,79.
- **El departamento importa de verdad.** Si se barajan los departamentos, el error del modelo de 2022 sube entre 14 % y 24 %: el modelo usa el nivel y la escala propios de cada serie.
- **Índice de El Niño validado.** El índice calculado aquí desde ERSSTv5 coincide con el ONI oficial de NOAA: correlación 0,99, diferencia media absoluta de 0,08 °C y la misma fase (Niño, Niña o neutro) el 98 % de los meses.
- **Las filas repetidas no cambian el resultado:** sin ellas, el modelo obtiene 0,98 (0,92-1,04) en desarrollo.

![Calibración del modelo](reports/figures/10_calibracion.png)

## Retraso de notificación: el supuesto principal

Un pronóstico en tiempo real no ve las semanas más recientes completas. Aquí se simula: en cada semana el modelo no ve las 2 semanas más recientes y las 3 anteriores le llegan incompletas (60, 85 y 95 % de los casos en el escenario central). **Estos porcentajes son supuestos**, porque el archivo no trae fechas de notificación, y todas las cifras dependen de ellos.

- Ignorar el retraso haría ver el pronóstico mejor de lo que es: el error de la persistencia baja 22 % sin retraso y sube 13 % en el escenario pesimista.
- La comparación con el modelo casi no cambia: su WIS relativo va de 0,95 a 0,97 entre los cuatro escenarios.

![Retraso de notificación](reports/figures/11_retraso.png)

## Líneas base

En desarrollo (2015-2022, 414 semanas de origen, 18 departamentos, escenario central):

| Línea base | WIS relativo a persistencia (IC 95 %) | Cobertura del intervalo 80 % |
|---|---|---|
| **Persistencia** (la última semana conocida se repite) | 1 (referencia) | 78 % |
| Media móvil de 4 semanas | 1,06 (1,03-1,09) | 76 % |
| Ingenuo estacional (misma semana del año anterior) | 1,87 (1,69-2,11) | 75 % |
| Climatología (semanas similares de años anteriores) | 2,01 (1,80-2,22) | 67 % |

El ciclo estacional promedio pronostica mal porque cada año los brotes llegan con distinta fuerza y en distinto momento. En los brotes de 2023-2024 la media móvil empeoró: 1,11 (1,06-1,20).

![Piura con el modelo](reports/figures/09_modelo_ejemplo_piura.png)

## Qué muestra la auditoría de los datos

- **1 065 274 casos notificados entre 2000 y 2025** en 23 departamentos y 662 distritos. 2023 y 2024 concentran la mitad de todos los casos de la serie.
- **La clasificación cambia con los años.** Antes de 2009 la mayoría de casos eran "probables"; desde 2023, 1-2 %. Por eso se pronostica el total de casos notificados.
- **El dengue llegó a zonas nuevas.** Ica, Ayacucho y Cusco casi no tenían casos antes de 2011-2015.
- **Calidad del archivo:** 43 296 registros traen una Ñ dañada (se repara), 81 casos tienen una semana 53 en un año de 52 semanas y 14 edades son imposibles. El 14 % de las filas son idénticas a otra; sin identificador no se puede saber si son duplicados o personas distintas.
- **Los ceros pueden reflejar falta de vigilancia**, no ausencia de dengue. Solo se pronostican los 18 departamentos con casos suficientes.

Detalle en [docs/DATOS.md](docs/DATOS.md).

## Diseño de la evaluación

Todo se fijó antes de ver los resultados que decide: qué se pronostica, cómo se valida y con qué métricas ([docs/DECISIONES.md](docs/DECISIONES.md) y [docs/CONTRATO.md](docs/CONTRATO.md)); el modelo, el criterio de fallo y una huella del código antes de las pruebas de 2023-2025 ([docs/PRERREGISTRO.md](docs/PRERREGISTRO.md)). Las pruebas se niegan a correr si el código cambió o si ya se ejecutaron. Todas las configuraciones probadas están en [docs/REGISTRO.md](docs/REGISTRO.md).

- Unidad: departamento y semana epidemiológica de inicio de síntomas.
- Métrica: WIS (puntuación de intervalos ponderada, 23 cuantiles) en escala logarítmica, relativo a la persistencia, con la media geométrica entre departamentos. Como secundaria, el WIS en número de casos.
- Validación: origen móvil semanal y reentrenamiento anual, sin datos futuros (hay pruebas automáticas que lo verifican).
- Durante la auditoría se vieron los totales semanales nacionales de 2025; ningún método se evaluó en ese año antes de la prueba final.
- Cada cifra de este README sale de `reports/*.json` y está en [docs/CIFRAS.md](docs/CIFRAS.md); una prueba falla si no coinciden.

## Hoja de ruta

| Versión | Contenido | Estado |
|---|---|---|
| v0.1.0 | Auditoría, diccionario de datos, tabla departamento × semana, decisiones previas | listo |
| v0.2.0 | Líneas base y sistema de evaluación | listo |
| v0.3.0 | Modelo con semanas previas e índices de El Niño, con intervalos | listo |
| v0.4.0 | Calibración, retraso, prueba de estrés 2023-2024 y prueba final 2025 | listo |
| v0.5.0 | Verificación de la reproducción y tabla para el dashboard | pendiente |
| v1.0.0 | Dashboard interactivo | pendiente |

## Reproducir

Requiere [uv](https://docs.astral.sh/uv/) y Python 3.11.

```bash
uv sync --extra dev
uv run python scripts/reproducir.py --descargar   # descarga el CSV (~118 MB), verifica su SHA-256, audita, evalúa y prueba
uv run python scripts/reproducir.py --sin-crudo   # sin descargar: evalúa desde la tabla incluida en el repo
```

Las pruebas de estrés y final no se vuelven a ejecutar: sus resultados están en `reports/prueba_estres.json` y `reports/prueba_final.json`, ligados al commit en que se corrieron.

## Datos

Ministerio de Salud del Perú, Centro Nacional de Epidemiología, Prevención y Control de Enfermedades (CDC Perú). [Vigilancia Epidemiológica de dengue](https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiol%C3%B3gica-de-dengue), Plataforma Nacional de Datos Abiertos, versión del 21 de octubre de 2026. Licencia Open Data Commons Attribution (ODC-BY).

Índices de El Niño: NOAA NCEI, [ERSSTv5](https://www.ncei.noaa.gov/pub/data/cmb/ersst/v5/index/) (Niño 3.4 y Niño 1+2), dominio público. Para validarlos se usó el [ONI oficial de NOAA CPC](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt). Copias fijadas en `data/external`.

El repositorio solo contiene agregados por departamento y semana; los registros individuales no se publican.

## Licencia

Código bajo licencia MIT.
