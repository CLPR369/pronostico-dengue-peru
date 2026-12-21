# Protocolo de la evaluación prospectiva (2026-2027)

Fijado el 18 de diciembre de 2026, antes de conocer ninguna de las semanas que se pronostican. Este documento
no se cambia después de publicado; cualquier desviación se anota al final, con fecha y motivo.

> Ejercicio de evaluación metodológica personal. No es un pronóstico oficial ni una alerta, no está avalado
> por el Ministerio de Salud ni por el CDC Perú, no sustituye su vigilancia y no debe usarse para decidir
> nada. La situación oficial del dengue está en la [sala situacional del CDC](https://www.dge.gob.pe/sala-situacional-dengue/).

## Por qué

La validación retrospectiva (2015-2025) no distinguió el modelo de la persistencia y tuvo dos límites: el
retraso de notificación era simulado y el registro previo no tenía un ancla externa. Esta evaluación quita
los dos: usa el dato tal como lo publica el CDC cada semana, con su retraso real, y cada pronóstico queda
fechado en un Release público de GitHub antes de que exista el dato que lo evalúa.

## Datos

- **Fuente:** la tabla "Dengue según semana epidemiológica y departamentos" de la sala situacional semanal
  de dengue del CDC-MINSA (`https://www.dge.gob.pe/portal/docs/vigilancia/sala/2026/SE<NN>/dengue.pdf`).
  Trae los casos de las 15 semanas más recientes por departamento, por semana de inicio de síntomas.
- **Misma serie que el entrenamiento:** los totales por departamento de 2021-2025 que publica el CDC
  coinciden exactamente con el CSV abierto con el que se entrenó el modelo, también con el corte a la SE 48.
- **Transcripción:** la tabla es una imagen y se transcribe a mano. Cada tabla debe cuadrar con sus propios
  totales por fila y por columna; si uno no cuadra, esa versión no se usa. Las transcripciones, la URL, la
  página y el SHA-256 de cada PDF están en `data/sala_situacional/`.
- **Segunda lectura:** cada tabla se leyó otra vez, celda a celda, desde una imagen de mayor resolución de la
  página y sin mirar la primera transcripción (`data/sala_situacional/verificacion/`). Las dos lecturas
  coinciden en las 2 341 celdas de las cinco tablas; una prueba automática exige que sigan coincidiendo.
- **Serie 2026:** cada semana se toma de la versión más reciente que la trae semana a semana. Las semanas
  que una versión posterior solo da como acumulado (1-15, 1-27, 1-30, 1-33) se escalan, en cascada, para
  sumar ese acumulado; así la suma 1-33 coincide con la versión SE 48. El ajuste es pequeño en la mayoría de
  departamentos (Lima 0,97; San Martín 0,99), pero grande donde muchos casos probables se descartaron
  después: Madre de Dios 0,40, Ucayali 0,80, Tumbes 0,82, Piura 0,87 (factor acumulado de las semanas más
  antiguas). Script: `scripts/serie_2026.py`; factores en `reports/retraso_real.json`.
- Datos agregados por departamento y semana. Ningún dato de pacientes.

## Pronóstico

- **Modelo:** la configuración principal registrada en `docs/PRERREGISTRO.md` (LightGBM sin El Niño), con
  el mismo código (`scripts/pronostico_prospectivo.py` se niega a correr si cambia la huella del modelo) y
  el mismo reentrenamiento anual del contrato. No se ajusta nada con los datos de 2026.
- **Origen:** la semana en curso. Lo visible llega hasta origen − 2, la última semana del informe más
  reciente, **tal como se publicó**: el retraso ya viene en el dato, así que no se simula.
- **Objetivos:** origen + 1 a origen + 4 (las mismas que en la validación). Los 18 departamentos del modelo.
- **Referencias:** persistencia (la principal: el último valor visible) y las demás líneas base del contrato.
- **Sensibilidad, no registrada como pronóstico:** el mismo modelo con lo visible corregido por el retraso
  real medido (`reports/retraso_real.json`).
- **Registro:** cada pronóstico se guarda en `forecasts/<año>-SE<semana>.csv` y `.json` (cuantiles, commit,
  huella del modelo, SHA-256 de la serie de entrada) y se publica como Release `pronostico-<año>-SE<semana>`
  antes de que el CDC publique cualquiera de sus semanas objetivo. Un pronóstico registrado no se rehace.

## Evaluación

- **Valor observado:** el de la semana objetivo en el informe publicado **8 semanas después** de ella
  (versión SE objetivo + 8). Las versiones de 1 a 4 semanas aparecen infladas entre 15 % y 28 % y luego
  bajan (casos probables que después se descartan); a las 8 semanas la diferencia con la versión más
  reciente medida es de alrededor de 4 %. Si falta ese informe, se usa el siguiente disponible.
  Se publicará también una lectura preliminar con la versión SE objetivo + 4, sin veredicto.
- **Métrica principal:** razón entre el error absoluto medio en escala log1p del modelo (mediana) y el de la
  persistencia, a 1 semana, sobre los 18 departamentos y todos los orígenes de la prueba formal.
  Intervalo de confianza: bootstrap por bloques de 4 orígenes, 2 000 remuestras, semilla 2026.
- **Secundarias:** la misma razón a 2-4 semanas, el WIS relativo en escala log (la métrica de la
  validación) y la cobertura del intervalo 80 %.
- **Criterio, fijado hoy:**
  - **Éxito:** razón < 0,90 y extremo superior del intervalo < 1.
  - **Fracaso:** razón ≥ 1.
  - **No concluyente:** cualquier otro resultado.
  - Los tres resultados se publican tal cual, en el README y en un Release.

## Etapas

1. **Piloto (origen 2026-SE50; objetivos SE 51-52 de 2026 y SE 1-2 de 2027).** Prueba el procedimiento de
   punta a punta. Un solo origen no tiene potencia: **es no concluyente por diseño** y no cuenta para el
   criterio. Si el modelo pierde, se publica igual con la nota "el piloto no superó a la persistencia; el
   protocolo sigue igual".
2. **Prueba formal (orígenes 2027-SE01 a 2027-SE13, uno por semana).** Es la que se juzga con el criterio.
   El veredicto se publica cuando exista el informe SE 21 de 2027 (8 semanas después del último objetivo).

## Reglas de pausa

- Si el CDC no publica el informe dos semanas seguidas o cambia el formato de la tabla, la prueba se pausa,
  se anota aquí y se evalúa con los orígenes que tengan dato.
- Si un origen no tiene informe nuevo, ese origen se salta (no se pronostica con datos viejos).

## Limitaciones conocidas

- La transcripción puede tener errores. Los totales detectan los de suma y la segunda lectura los de lectura,
  pero las dos lecturas siguen el mismo procedimiento y podrían repetir un mismo error de imagen.
- El modelo se entrenó con datos finales del CSV; en el origen ve datos provisionales del informe, que
  primero se inflan y luego bajan. Eso puede perjudicarlo frente a la persistencia, que ve lo mismo.
- 2026-2027 es una epidemia con un El Niño fuerte probable: un régimen poco visto en el entrenamiento.
- Con 13 orígenes y semanas correlacionadas, la potencia es baja: "no concluyente" es un resultado esperable.

## Desviaciones

- **Pronóstico nacional en el panel (18 de diciembre de 2026).** Al principio el panel no mostraba ninguna
  cifra del pronóstico. Ahora muestra la suma nacional de los 18 departamentos (mediana, persistencia y una
  banda aproximada), con fechas reales y el aviso de que es experimental y no es una alerta. Las cifras por
  departamento siguen fuera del panel; están en el Release. No cambia el pronóstico, el modelo ni la
  evaluación.
- **Margen del pronóstico nacional en el panel (19 de diciembre de 2026).** La banda que sumaba los intervalos
  del 80 % de cada departamento se reemplazó por un margen empírico: los percentiles 10 y 90 del cociente entre
  el total nacional real y la suma de las medianas del modelo en 2015-2025, por anticipación. Solo cambia cómo
  se muestra; la evaluación sigue siendo la del protocolo.
- **Pronóstico por departamento en el panel (21 de diciembre de 2026).** A pedido del autor, la vista del
  pronóstico 2027 añade un selector con el pronóstico registrado de cada departamento (las cifras del Release
  `pronostico-2026-SE50`, sin cambios). Antes se había decidido no mostrarlas para que no se leyeran como
  situación actual. Para reducir ese riesgo: el selector no trae ningún departamento elegido; la cifra principal
  es el intervalo del 80 % y la mediana va en segundo plano; cada departamento muestra cuántas semanas de cada
  10 ese intervalo contuvo la cifra notificada en 2015-2025, sin umbral; se compara con la persistencia y se
  dice que, en las semanas 1-2 de enero de 2016-2025 a la misma anticipación, la persistencia quedó más cerca
  6 de cada 10 veces; las semanas incompletas van marcadas; y se aclara que un departamento solo no decide nada,
  porque la prueba formal junta los 18. En 14 de los 18 departamentos la mediana supera también al valor de la
  semana 47, más completo, así que el sesgo al alza no se explica solo por la semana 48 incompleta. La
  evaluación sigue siendo la del protocolo.
