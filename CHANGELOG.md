# Cambios

## 0.11.0 (diciembre de 2026): pronóstico 2027 por departamento

- La vista «Pronóstico 2027» tiene un selector con el pronóstico registrado de cada uno de los 18 departamentos. No trae ninguno elegido de antemano.
- Para cada departamento muestra primero el margen del 80 % y después la cifra central, cuántas semanas de cada 10 ese margen acertó en 2015-2025, la regla simple y un gráfico con las semanas incompletas marcadas.
- Aclara que una cifra mayor que la regla simple no significa que se espere un aumento: en las primeras semanas de enero de 2016-2025 la regla simple quedó más cerca 6 de cada 10 veces. También aclara que un departamento solo no decide la prueba.
- `scripts/evaluar_prospectivo.py` guarda los pronósticos por departamento en `data/panel/prospectivo.json` (los mismos valores del Release).

## 0.10.5 (diciembre de 2026): ajustes tras una revisión externa

- La cifra de la primera semana de 2027 va con su margen (en el pasado, la cifra real quedó entre 0,6 y 2,6 veces la del modelo en 8 de cada 10 semanas) y con una referencia: la semana más alta de 2026 hasta ahora.
- El gráfico explica en el propio punto que la última semana baja porque aún faltan casos por llegar. El margen ahora es empírico y se ve.
- Nueva explicación de por qué el modelo espera más que la regla simple, con la advertencia de las semanas recientes infladas.
- El gráfico se revisó en el ancho de un celular: título en dos líneas, menos marcas en el eje y leyenda más corta.

## 0.10.4 (diciembre de 2026): un panel para cualquier lector

- La vista inicial, "Pronóstico 2027", responde en lenguaje simple tres preguntas: cuántos casos espera el modelo para la primera semana de 2027, si ya se sabe si acertó y si es un buen modelo.
- El gráfico usa nombres llanos y trae una guía de lectura. El detalle técnico pasa a un desplegable.
- Cada pestaña abre con un resumen en pocas palabras. El descargo se reescribió en lenguaje simple.

## 0.10.3 (diciembre de 2026): el inicio de 2027 a la vista

- Gráfico principal de la vista en curso: casos nacionales de 2026 y el pronóstico registrado para las semanas 51-52 de 2026 y 1-2 de 2027, con semanas y meses en el eje x y una línea donde empieza 2027. Solo la suma nacional; nada por departamento.
- Segunda lectura, celda a celda, de las cinco tablas transcritas del CDC: coinciden las 2 341 celdas. Una prueba exige que sigan coincidiendo.

## 0.10.2 (diciembre de 2026): por departamento a un clic

- Los pronósticos retrospectivos por departamento vuelven a su propia pestaña, "Por departamento (2015-2025)".
- El título del panel ya no dice "por departamento": el subtítulo aclara que la validación es por departamento (2015-2025) y el seguimiento 2026-2027 es nacional.
- La vista en curso indica dónde buscar un departamento y que el pronóstico piloto por departamento está en los Releases.

## 0.10.1 (diciembre de 2026): lo prospectivo primero

- El panel abre en la evaluación en curso 2026-2027, con el resultado retrospectivo en una franja visible arriba.
- "Evaluación" y "Pronósticos por departamento" se unen en "Cómo se validó: 2015-2025": resumen visible y detalle en desplegables. No se quitó ningún contenido; los enlaces viejos (`?vista=evaluacion`, `?vista=serie`) siguen funcionando.
- El README abre con qué es, qué se encontró y qué sigue.

## 0.10.0 (diciembre de 2026): evaluación prospectiva

- Serie 2026 por departamento y semana, transcrita de cinco salas situacionales semanales del CDC-MINSA (SE 21, 38, 42, 46 y 48) y validada con los totales de cada tabla (`scripts/serie_2026.py`, `data/sala_situacional/`).
- Retraso real medido entre informes sucesivos (`reports/retraso_real.json`, figura 13): las semanas recientes aparecen infladas y luego bajan; la última llega incompleta.
- Protocolo de la evaluación prospectiva con criterio de éxito, fracaso y no concluyente fijado antes del dato (`docs/PROSPECTIVO.md`).
- Pronóstico piloto con origen en la semana 50 de 2026 (`forecasts/`), generado con el modelo registrado sin cambios (`scripts/pronostico_prospectivo.py`) y script de evaluación (`scripts/evaluar_prospectivo.py`).
- El modelo, su código y su huella no cambian.

## 0.9.4 (diciembre de 2026): últimos ajustes antes de publicar

- El historial se consolidó antes de publicar para proteger celdas pequeñas (detalle en `docs/PRERREGISTRO.md`); el repositorio público nunca contuvo los valores retirados.
- El tag v0.9.3 apunta a un commit cuyo único fallo en la CI fue una línea demasiado larga en `scripts/capturas.py`, sin cambio funcional; se corrigió en el commit siguiente y el tag no se movió.
- El README y el panel dicen que el error por departamento no sirve para comparar departamentos; el README aclara la convención decimal.
- La CI corre `pip-audit` sobre las dependencias cada semana.

## 0.9.3 (diciembre de 2026): panel en español

- El panel se abre en español y tiene un selector para verlo en inglés (`?lang=en`); el descargo y el titular siguen en los dos idiomas.
- El color de acento pasa a magenta, como el panel de reclamos en salud.
- Las pruebas del panel recorren las tres vistas en los dos idiomas.

## 0.9.2 (diciembre de 2026): revisión antes de publicar

- Historial: las versiones v0.1.0 a v0.4.0 contenían en `docs/DATOS.md` y `reports/auditoria.json` la edad máxima y cinco porcentajes anuales que permitían deducir celdas ocultas. Se reemplazaron en los commits antiguos antes de publicar; los identificadores de commit cambiaron (correspondencia en `docs/PRERREGISTRO.md`). El código y la huella del prerregistro no cambian.
- README: sección "Qué no se puede concluir"; la prueba final se describe como fijada de antemano con registro autodeclarado; hipótesis sobre la calibración baja de Ica y Ayacucho; independencia institucional; aviso de que el panel tarda en despertar.
- Panel: independencia institucional en el pie, totales de 2025 vistos en la auditoría y nota sobre Ica y Ayacucho en el método.
- `CITATION.cff` para citar el repositorio.

## 0.9.1 (diciembre de 2026): antes de publicar

- Titular: "no se distinguió claramente de la persistencia", con una línea que explica por qué 0,93 en escala log y 1,13 en número de casos no se contradicen.
- Se explica junto a la cifra principal por qué el IC de 2025 excluye el 1 y la permutación da p = 0,25: el IC bootstrap es demasiado estrecho y la conclusión se apoya en la permutación.
- Panel: la tarjeta de cobertura nombra su intervalo; Ica y Ayacucho se marcan con texto neutro ("low model calibration") sin símbolo; el descargo dice que no sustituye la vigilancia oficial; el método aclara que la definición de caso y la vigilancia varían por DIRESA; la prueba final se rotula "plan fixed beforehand"; ajustes para móvil (375 px).
- README: inicio en inglés con qué se hizo, qué se encontró y qué se aprendió, captura del panel y autoría con un asistente de IA; el registro previo se declara autodeclarado y del mismo día.
- Auditoría: sin vulnerabilidades conocidas en las dependencias (pip-audit) y sin secretos, correos personales, rutas locales ni datos crudos en el historial.

## 0.9.0 (diciembre de 2026): panel

- Panel en Streamlit (`app/app.py`, en inglés, titular y descargo también en español) con tres vistas: evaluación (pantalla de inicio), pronósticos por departamento y método. Solo lee `data/panel`; no carga el modelo.
- Avisos dentro de los gráficos: retrospectivo, cobertura real ≈84 % del IC nominal 95 %, últimas 8 semanas de 2025 provisionales, calibración baja en Ica y Ayacucho, departamentos no pronosticados con su motivo y la nota de que el error por departamento no evalúa a las oficinas regionales de salud.
- Método: prerregistro con su commit, fecha y huella, y la aclaración de que la fecha es autodeclarada; la regla 1-4 es propia; diferencias entre plataformas; huellas de los datos y de la tabla.
- Pruebas del panel: arranque con la tabla real, descargo en las tres vistas, palabras, colores y columnas prohibidas, contraste WCAG AA, dependencias sin LightGBM. La CI las corre en un trabajo aparte.
- Dependencias del panel aparte (`app/requirements.txt`, con hashes) para no cambiar la huella del prerregistro.
- Capturas generadas por script (`scripts/capturas.py`).
- Tolerancias entre plataformas como contrato: la CI falla si una diferencia supera lo que declara el README (prueba que los mantiene iguales).
- Resumen en inglés al inicio del README.

## 0.5.0 (diciembre de 2026): verificación

- README: aviso de casos notificados y de uso no operativo en la primera línea; resultado prerregistrado con el 1,13 en número de casos junto al 0,93; conclusión "no supera claramente a la persistencia"; criterio de fallo declarado permisivo; advertencia de calibración baja en Ica y Ayacucho. Una prueba exige estos textos.
- Sensibilidad exploratoria: departamentos con más error que la persistencia (en 2025, 6 de 18 en escala log y 9 de 18 en número de casos) e IC con bloques de 26 y 52 semanas.
- Supresión complementaria: los porcentajes anuales nacionales que permitían deducir una celda oculta de 1-4 casos se ocultan; la edad máxima deja de publicarse; prueba de que ningún agregado revela una celda oculta.
- Licencia: los datos derivados siguen bajo ODC-BY, con la transformación descrita.
- `requirements.txt` con hashes; CI con un trabajo que reproduce todo en un clon limpio de Linux y compara las cifras. En Ubuntu, LightGBM da diferencias pequeñas frente a Windows (WIS relativo ±0,01, p ±0,03) que no cambian conclusiones; la comparación usa tolerancias entre plataformas.
- Tabla liviana para el panel (`data/panel`, 1,6 MB) con esquema versionado y pruebas.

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
