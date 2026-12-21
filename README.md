# Pronóstico semanal de dengue por departamento en el Perú

> **Casos de dengue *notificados* (no incidencia) por semana de inicio de síntomas; menos notificación puede reflejar menos vigilancia. Proyecto académico personal: no sirve para decisiones de brote, alerta ni asignación de recursos.** Proyecto independiente: no está afiliado al Ministerio de Salud ni al CDC Perú, no es una fuente oficial y no tiene relación con mi empleador. La situación oficial del dengue está en la [sala situacional del CDC](https://www.dge.gob.pe/sala-situacional-dengue/).

- **Qué es:** un modelo que pronostica cuántos casos de dengue se notificarán en cada departamento del Perú de 1 a 4 semanas antes, y una evaluación honesta de si eso sirve.
- **Qué se encontró:** en 2015-2025 no se distinguió claramente de una regla simple, repetir la última semana conocida (WIS relativo 0,93 en 2025; permutación p = 0,25).
- **Qué sigue:** desde el 18 de diciembre de 2026 el mismo modelo pronostica semanas que nadie conoce todavía y cada pronóstico queda fechado en un [Release](../../releases) antes del dato. La prueba formal son las semanas 1 a 13 de 2027; su resultado se publicará hacia mayo de 2027, sea cual sea ([más abajo](#evaluación-prospectiva-en-curso-2026-2027)).

**Estado: v0.11.0.** Panel interactivo: [pronostico-dengue-peru-4yfhtfzannuchhf6mzbqjz.streamlit.app](https://pronostico-dengue-peru-4yfhtfzannuchhf6mzbqjz.streamlit.app/) · Primer pronóstico registrado: [Release pronostico-2026-SE50](../../releases/tag/pronostico-2026-SE50).

**In English.**
- **What I did:** tested whether a machine-learning model (LightGBM) forecasts reported dengue cases 1 to 4 weeks ahead in 18 Peruvian departments better than simply repeating the last observed week. Every week of 2015-2025 was re-forecast with only the data available at the time, including a simulated reporting delay. The model, the failure criterion and a fingerprint of the code were committed before the 2023-2025 tests (self-declared: same day, see below).
- **What I found:** the model was **not clearly distinguishable from persistence**. In 2025 its relative error was 0.93 on the log scale but 1.13 (worse) in number of cases; the permutation test gave p = 0.25. Its 80 % intervals were well calibrated overall, but not in two departments.
- **What comes next (in progress):** a prospective test. Each week the frozen model forecasts weeks that nobody has seen yet, from the Ministry's weekly report, and the forecast is published as a dated GitHub Release before the data exist. Success, failure and inconclusive were defined in advance ([protocol, in Spanish](docs/PROSPECTIVO.md)). Comparing five official weekly reports also showed the real reporting pattern: a week first appears about 27 % higher than it will be, then falls as probable cases are discarded.
- **What I learned:** a simple baseline is hard to beat at 1-4 weeks; a careful evaluation (reporting delay, interval checks, a plan fixed in advance) matters more than the model; the same code gives slightly different numbers on Windows and Linux.
- The code was written with an AI assistant (Claude) and reviewed by me. Academic project; not for outbreak, alert or resource-allocation decisions. The [interactive panel](#panel) is in Spanish with an English option (`?lang=en`); the rest of this README is in Spanish ([leer en español](#resultado)).

![Panel: ongoing 2026-2027 view](reports/figures/panel_prospectivo.png)

¿Puede un modelo de aprendizaje automático pronosticar mejor que una regla simple los casos de dengue que se notificarán en las próximas 1 a 4 semanas en 18 departamentos del Perú? Este proyecto responde con una validación retrospectiva: cada semana de 2015 a 2025 se simula usando solo los datos que habrían estado disponibles en ese momento. El modelo, el criterio de fallo y una huella del código se fijaron en un commit **antes** de mirar 2023-2025 ([docs/PRERREGISTRO.md](docs/PRERREGISTRO.md)). Ese registro es autodeclarado: se hizo el mismo día que las pruebas, en un repositorio local, y los totales nacionales de 2025 ya se habían visto en la auditoría; el historial de git muestra el orden de los pasos, pero no prueba cuándo se dieron.

**Resultado de la prueba final fijada de antemano (2025, registro autodeclarado):** WIS relativo a la persistencia 0,93 (IC bootstrap nominal 95 %, cobertura empírica ≈84 %: 0,84-0,98; permutación p = 0,25); en número de casos, 1,13 (peor). 2015-2022: sin diferencia detectable (0,98). 2023-2024, un solo brote: 0,86, sugestivo y exploratorio. **Conclusión: el modelo no supera claramente a la persistencia.**

El IC excluye el 1 y la permutación no, porque son métodos distintos: el IC bootstrap resultó demasiado estrecho (en simulación cubre ≈84 %, no 95 %), mientras que la prueba de permutación es exacta si los dos métodos son igual de buenos; por eso la conclusión se apoya en la permutación. La escala logarítmica (la métrica principal, fijada en la v0.2.0 antes del modelo) mide errores relativos y da el mismo peso a cada departamento; en número de casos pesan más las semanas y los departamentos con muchos casos.

![El modelo frente a la persistencia en las tres evaluaciones](reports/figures/12_tres_evaluaciones.png)

## Evaluación prospectiva en curso (2026-2027)

Un pronóstico que solo se evalúa sobre el pasado no prueba que sirva. Por eso el mismo modelo, sin cambios, ahora pronostica semanas que todavía no ocurrieron o que nadie conoce aún, con el dato tal como lo publica el CDC cada semana. Cada pronóstico se publica como un [Release](../../releases) fechado antes de que exista el dato que lo evalúa, y el criterio de éxito, fracaso y "no concluyente" se fijó antes de empezar ([docs/PROSPECTIVO.md](docs/PROSPECTIVO.md)).

- **Datos de 2026:** el CSV abierto llega hasta 2025. Los datos de 2026 salen de la sala situacional semanal del CDC-MINSA, cuya tabla por departamento y semana se transcribe, se valida con sus propios totales y se lee una segunda vez celda a celda: las 2 341 celdas coinciden ([data/sala_situacional](data/sala_situacional)). Es la misma serie: los totales por departamento de 2021-2025 del CDC coinciden exactamente con el CSV.
- **Hallazgo: el retraso real no es el que se suponía.** Comparando cinco informes sucesivos, una semana aparece primero **alrededor de 27 % más alta** de lo que quedará (entre 1 y 3 semanas después), y luego baja a medida que se descartan casos probables; a las 8 semanas la diferencia es de ~4 %. La última semana de cada informe, en cambio, llega incompleta (~70 %). La validación retrospectiva solo simulaba lo segundo ([reports/retraso_real.json](reports/retraso_real.json); son pocas comparaciones y a nivel nacional).
- **Piloto, origen 18 de diciembre de 2026 (semana 50):** pronóstico de las semanas 51 y 52 de 2026 y 1 y 2 de 2027 para 18 departamentos ([forecasts/2026-SE50.csv](forecasts/2026-SE50.csv)). Un solo origen no tiene potencia: **es no concluyente por diseño** y se publicará su resultado, sea cual sea.
- **Prueba formal:** un pronóstico por semana, de la semana 1 a la 13 de 2027. Éxito si el error a 1 semana es menor que 0,90 veces el de la persistencia y el intervalo de confianza queda bajo 1; fracaso si llega a 1 o más; lo demás, no concluyente. "No concluyente" es un resultado esperable con 13 semanas.
- Los pronósticos no se muestran en el panel como "situación actual": son un registro para evaluar el método, no un aviso.

![La misma semana cambia de un informe al siguiente](reports/figures/13_retraso_real.png)

## Resultado

La regla a superar es la **persistencia**: "la próxima semana habrá tantos casos como la última semana conocida". Fue la mejor de cuatro líneas base. El modelo es un LightGBM global que aprende a corregirla con las semanas previas, la estación y el total nacional. Se evaluó en tres periodos; los dos últimos se ejecutaron una sola vez:

| Periodo | Semanas de origen | WIS relativo a persistencia (IC bootstrap nominal 95 %) | Prueba de permutación | En número de casos | Cobertura del intervalo 80 % |
|---|---|---|---|---|---|
| Desarrollo 2015-2022 | 414 | 0,98 (0,92-1,04) | p = 0,48 | 0,95 | 79 % |
| Estrés: brotes 2023-2024 | 101 | 0,86 (0,79-0,98) | p = 0,06 (calculada después) | 0,93 | 86 % |
| Final 2025 | 50 | 0,93 (0,84-0,98) | p = 0,25 | 1,13 | 86 % |

Un WIS relativo menor que 1 significa menos error que la persistencia. La métrica principal usa la escala logarítmica (errores relativos); "en número de casos" es la secundaria, con la misma media geométrica entre departamentos.

- **En 2015-2022 no se detecta diferencia.** El intervalo no descarta que el modelo sea 8 % mejor ni que sea 4 % peor.
- **2023-2024 es un solo brote.** El modelo tuvo 14 % menos error, pero la prueba de permutación no es significativa (p = 0,06) y se calculó después de ver el resultado, con los mismos pronósticos. Es un resultado sugestivo y exploratorio.
- **En 2025 el signo depende de la escala.** En escala logarítmica, 0,93; en número de casos, 1,13 (peor). El modelo tuvo más error que la persistencia en 6 de 18 departamentos en escala logarítmica y en 9 de 18 en número de casos (estos conteos pueden variar en uno entre sistemas, porque hay departamentos con razones muy cercanas a 1). Si se suman los errores de todos los departamentos en vez de promediar por departamento, el resultado en casos es 0,96, porque pesan más los departamentos grandes. Sin las 8 últimas semanas, que pueden tener notificaciones tardías pendientes, la escala logarítmica da 0,94 (0,83-0,98).
- **El criterio de fallo (>1,10) era permisivo: pasarlo no equivale a validar el modelo.** El modelo lo pasó en 2023-2024 y en 2025, junto con el de cobertura (no menor que 60 %).
- **El retraso de notificación de la validación es un supuesto, no un dato observado** (el patrón real, medido después en los informes semanales, se describe [arriba](#evaluación-prospectiva-en-curso-2026-2027)). Los demás contrastes son exploratorios y no tienen corrección por multiplicidad.**
- La cobertura del 86 % en las pruebas, mayor que el 80 % nominal, indica intervalos algo anchos en esos años (la persistencia tuvo 82 % en 2023-2024).

### Por qué los intervalos de confianza se leen con cautela

Los intervalos se obtienen remuestreando bloques de 13 semanas. Una simulación con métodos intercambiables mostró que el intervalo "del 95 %" contiene el valor verdadero solo el 84 % de las veces: con 8 años de datos y pocos brotes hay menos información de la que parece. Por eso se reporta también una prueba de permutación por bloques, que es exacta bajo la hipótesis de igualdad. Con bloques de 26 semanas, el intervalo de 2015-2022 es 0,98 (0,92-1,06); los bloques más largos no arreglan el problema, porque quedan muy pocos bloques ([reports/sensibilidad.json](reports/sensibilidad.json)).

## Qué no se puede concluir

- Que el modelo sea mejor que la persistencia: ninguna prueba lo distingue con claridad y en número de casos fue peor en 2025.
- Que sirva para alerta temprana o para asignar recursos: no se evaluó en uso real y la detección de semanas altas fue igual a la de la persistencia.
- Que El Niño no influya en el dengue: solo se probó que no mejora el pronóstico a 1-4 semanas.
- Que los resultados retrospectivos valgan con el retraso real: ahí el retraso es simulado y se evaluó contra datos ya corregidos por el portal. Para eso está la evaluación prospectiva.
- Que el error de un departamento refleje el trabajo de su oficina regional de salud, ni que los departamentos puedan compararse entre sí por su error.

## Lo que mostró la evaluación

- **El Niño no mejora el pronóstico a 1-4 semanas.** Con los índices Niño 3.4 y Niño 1+2, el error frente al modelo sin ellos fue 1,02 (1,00-1,04) en desarrollo (permutación p = 0,10). En desarrollo, el modelo con El Niño obtuvo 1,00 (0,95-1,06) frente a la persistencia. Por la regla de empate fijada de antemano se eligió el modelo más simple, sin El Niño. En las pruebas, la versión con El Niño obtuvo 0,87 (0,80-0,99) en 2023-2024 y 0,96 (0,87-1,01) en 2025. Esto no dice que El Niño no influya en el dengue; dice que, a este horizonte, su efecto ya está en los casos recientes.
- **Los intervalos están bien calibrados en conjunto, no en todos los departamentos.** La cobertura del 80 % fue de 79 % en desarrollo y se mantiene en los cuatro horizontes. El 53 % de los valores observados cae en la mitad inferior del pronóstico: el modelo tiende a sobreestimar un poco. **Ica (58 %) y Ayacucho (64 %): calibración baja; intervalos poco fiables.** Son departamentos donde el dengue llegó hace poco. La causa no se estudió: puede venir del retraso supuesto o de esa llegada reciente (hipótesis, no verificada), y no dice nada sobre la calidad de la notificación local.
- **Semanas altas.** Para detectar las semanas por encima del percentil 90 histórico de cada departamento (22 % de las semanas evaluadas), la precisión promedio del modelo fue 0,80 y la de la persistencia 0,79. No hay capacidad de detección de brotes demostrada.
- **El departamento importa de verdad.** Si se barajan los departamentos, el error del modelo de 2022 sube entre 14 % y 24 %: el modelo usa el nivel y la escala propios de cada serie.
- **Índice de El Niño validado.** El índice calculado aquí desde ERSSTv5 coincide con el ONI oficial de NOAA: correlación 0,99, diferencia media absoluta de 0,08 °C y la misma fase (Niño, Niña o neutro) el 98 % de los meses.
- **Las filas repetidas no cambian el resultado:** sin ellas, el modelo obtiene 0,98 (0,92-1,04) en desarrollo.

![Calibración del modelo](reports/figures/10_calibracion.png)

## Retraso de notificación: el supuesto principal

Un pronóstico en tiempo real no ve las semanas más recientes completas. Aquí se simula: en cada semana el modelo no ve las 2 semanas más recientes y las 3 anteriores le llegan incompletas (60, 85 y 95 % de los casos en el escenario central). **Estos porcentajes son supuestos**, porque el archivo no trae fechas de notificación, y todas las cifras dependen de ellos. Los informes semanales de 2026 mostraron después que la última semana llega al ~70 %, cerca del supuesto, pero que las semanas de 1 a 3 semanas de antigüedad aparecen infladas y luego bajan, algo que la simulación no contemplaba.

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
- Las cifras usan coma decimal en este README y punto en el panel. Cada cifra de este README sale de `reports/*.json` y está en [docs/CIFRAS.md](docs/CIFRAS.md); una prueba falla si no coinciden.

## Panel

[Panel en Streamlit](https://pronostico-dengue-peru-4yfhtfzannuchhf6mzbqjz.streamlit.app/) (en español, con opción en inglés), escrito para cualquier lector, con cuatro vistas: el pronóstico 2027 (se abre en ella; responde en lenguaje simple cuánto espera el modelo, si ya se sabe si acertó y si es un buen modelo, con el detalle técnico en un desplegable), los pronósticos retrospectivos por departamento 2015-2025, cómo se validó 2015-2025 (resumen, con el detalle en un desplegable) y el método. La vista del pronóstico 2027 muestra la suma nacional y, con un selector, el pronóstico registrado de cada uno de los 18 departamentos (intervalo del 80 % del modelo, cifra central, cuántas veces ese intervalo acertó en 2015-2025 y la regla simple, que en eneros pasados quedó más cerca 6 de cada 10 veces), sin departamento elegido de antemano y con el aviso de que no es una alerta; los pronósticos registrados completos están en los Releases. Lee solo `data/panel/pronosticos.parquet` (1,6 MB, esquema versionado en `src/dengue/esquema.py`), `data/panel/resumen.json` y `data/panel/prospectivo.json`; no carga el modelo ni recalcula nada. Los avisos (retrospectivo, cobertura real del IC, semanas finales provisionales, calibración baja en Ica y Ayacucho, no es una alerta) van dentro de los gráficos. Las pruebas comprueban que el panel arranca con la tabla real, que el descargo aparece en todas las vistas, que el resultado nulo se ve al abrir, que no hay palabras, colores ni columnas prohibidas, que el pronóstico por departamento no destaca ninguno de antemano y muestra la regla simple, y que el contraste de los textos cumple WCAG AA.

![Panel: cómo se validó](reports/figures/panel_validacion.png)

![Panel: pronósticos retrospectivos de Piura](reports/figures/panel_serie.png)

```bash
uv run --with-requirements app/requirements.txt streamlit run app/app.py
uv run --with-requirements app/requirements.txt pytest tests/test_panel_app.py
uv run --with-requirements app/requirements.txt --with playwright python scripts/capturas.py   # rehace las capturas con el Chrome o Edge instalado
```

En Streamlit Community Cloud la app se suspende si nadie la usa; la primera visita puede tardar unos 30 segundos en despertarla.

Las dependencias del panel están aparte, en `app/requirements.txt` (con hashes, sin LightGBM), para que arranque rápido y no cambien la huella del prerregistro.

## Hoja de ruta

| Versión | Contenido | Estado |
|---|---|---|
| v0.1.0 | Auditoría, diccionario de datos, tabla departamento × semana, decisiones previas | listo |
| v0.2.0 | Líneas base y sistema de evaluación | listo |
| v0.3.0 | Modelo con semanas previas e índices de El Niño, con intervalos | listo |
| v0.4.0 | Calibración, retraso, prueba de estrés 2023-2024 y prueba final 2025 | listo |
| v0.5.0 | Verificación: reproducción en Linux, supresión complementaria, tabla para el panel | listo |
| v0.9.0 | Panel interactivo | listo |
| v0.9.2 | Revisión antes de publicar: historial sin valores deducibles, textos de lo que no se puede concluir | listo |
| v0.9.3 | Panel en español con opción en inglés | listo |
| v0.9.4 | Ajustes finales antes de publicar y auditoría semanal de dependencias | listo |
| v0.10.0 | Evaluación prospectiva: serie 2026 desde los informes del CDC, retraso real medido, protocolo y pronóstico piloto | listo |
| v0.10.1 | El panel abre en la evaluación en curso; la validación 2015-2025 queda resumida en una pestaña | listo |
| v0.10.2 | Vista por departamento en su propia pestaña; el título ya no promete cifras por departamento para 2026-2027 | listo |
| v0.10.3 | El panel muestra el pronóstico nacional del inicio de 2027; segunda lectura de las tablas del CDC | listo |
| v0.10.4 | Panel en lenguaje simple para cualquier lector | listo |
| v0.10.5 | Ajustes tras una revisión externa: margen, referencia y lectura en el celular | listo |
| v0.11.0 | Pronóstico 2027 por departamento en el panel | listo |
| v1.0.0 | Publicación | pendiente |

## Reproducir

Requiere [uv](https://docs.astral.sh/uv/) y Python 3.11 (uv lo instala). En Linux, LightGBM necesita la biblioteca OpenMP del sistema (`sudo apt install libgomp1` en Ubuntu). Sin uv: `pip install -r requirements.txt` (versiones fijadas con hashes).

```bash
uv sync --extra dev
uv run python scripts/reproducir.py --descargar   # descarga el CSV (~118 MB), verifica su SHA-256, audita, evalúa y prueba
uv run python scripts/reproducir.py --sin-crudo   # sin descargar: evalúa desde la tabla incluida en el repo

# evaluación prospectiva (el código de los scripts está en src/, de ahí PYTHONPATH)
uv run python scripts/serie_2026.py                                       # serie 2026 desde las transcripciones
PYTHONPATH=src uv run python scripts/pronostico_prospectivo.py --origen 2026-50   # no sobrescribe uno registrado
PYTHONPATH=src uv run python scripts/evaluar_prospectivo.py               # evalúa lo que ya tenga dato
```

En la misma plataforma (Windows, donde se calcularon las cifras publicadas) la reproducción da cifras idénticas. En Linux, LightGBM y el redondeo en los bordes de los intervalos producen diferencias pequeñas, sin cambiar ninguna conclusión. La CI rehace todo en un clon limpio de Linux y falla si alguna diferencia supera estas tolerancias: 0,015 en el WIS relativo y las coberturas agregadas, 0,05 por departamento, 0,04 en los valores p, 1 en los conteos de departamentos y 0,15 en las razones por departamento en número de casos ([scripts/comparar_reportes.py](scripts/comparar_reportes.py)). Las pruebas de estrés y final no se vuelven a ejecutar: sus resultados están en `reports/prueba_estres.json` y `reports/prueba_final.json`, ligados al commit en que se corrieron.

## Datos

Ministerio de Salud del Perú, Centro Nacional de Epidemiología, Prevención y Control de Enfermedades (CDC Perú). [Vigilancia Epidemiológica de dengue](https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiol%C3%B3gica-de-dengue), Plataforma Nacional de Datos Abiertos, versión del 21 de octubre de 2026. Licencia Open Data Commons Attribution (ODC-BY).

Datos de 2026: Ministerio de Salud del Perú, CDC Perú, [salas situacionales de dengue](https://www.dge.gob.pe/sala-situacional-dengue/) semanales (PDF), información pública. Se transcribieron a mano solo las cifras agregadas por departamento y semana, con la fuente, la página y el SHA-256 de cada PDF en `data/sala_situacional/fuentes.csv`; una segunda lectura independiente coincide en todas las celdas, aunque un mismo error de lectura repetido en ambas no se detectaría.

Índices de El Niño: NOAA NCEI, [ERSSTv5](https://www.ncei.noaa.gov/pub/data/cmb/ersst/v5/index/) (Niño 3.4 y Niño 1+2), dominio público. Para validarlos se usó el [ONI oficial de NOAA CPC](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt). Copias fijadas en `data/external`.

Descargado el 16 de diciembre de 2026. **Los datos se transformaron:** se agregaron por departamento y semana, se repararon textos dañados y se ocultaron las celdas de detalle con 1 a 4 casos (y los porcentajes anuales que permitirían deducirlas). La tabla derivada (`data/processed`) se redistribuye bajo la misma licencia ODC-BY, con esta atribución.

Los registros individuales del archivo original solo se leen en la máquina de quien reproduce el análisis, para agregarlos; ningún registro individual, edad, sexo ni localidad se publica en el repositorio, en las figuras ni en el panel. Una prueba automática comprueba que ningún agregado publicado permita deducir una celda oculta.

## Licencia

Código bajo licencia MIT. Datos derivados bajo ODC-BY (ver [Datos](#datos)); índices de NOAA en dominio público.
