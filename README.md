# Pronóstico semanal de dengue por departamento en el Perú

**Estado: en construcción (v0.3.0, primer modelo).** Faltan la prueba de estrés 2023-2024, la prueba final 2025 y el dashboard.

El objetivo es pronosticar, con 1 a 4 semanas de anticipación, los casos de dengue notificados en 18 departamentos del Perú, y evaluar con rigor si un modelo de aprendizaje automático supera a líneas base simples. La evaluación es retrospectiva: se simula cada semana de 2015 a 2025 usando solo los datos disponibles hasta esa semana.

> Es un ejercicio de pronóstico retrospectivo con datos abiertos, no un sistema de alerta ni un producto oficial del Ministerio de Salud.

![Casos de dengue por semana de inicio de síntomas](reports/figures/01_serie_semanal_nacional.png)

## Qué muestra la auditoría

- **1 065 274 casos notificados entre 2000 y 2025** en 23 departamentos y 662 distritos. 2023 y 2024 concentran la mitad de todos los casos de la serie (257 mil y 272 mil).
- **La clasificación cambia con los años.** Antes de 2009 la mayoría de casos eran "probables" (47-94 %); entre 2009 y 2014, casi ninguno; desde 2023, 1-2 %. Por eso se pronostica el total de casos notificados y no solo los confirmados.
- **El dengue llegó a zonas nuevas.** Ica, Ayacucho y Cusco casi no tenían casos antes de 2011-2015.
- **Calidad del archivo:** 43 296 registros traen una Ñ dañada (se repara), 81 casos tienen una semana 53 en un año de 52 semanas y 14 edades son imposibles. El 14 % de las filas son idénticas a otra; sin identificador no se puede saber si son duplicados o personas distintas, y se concentran en los años de brote.

Detalle completo en [docs/DATOS.md](docs/DATOS.md).

![Casos por departamento y año](reports/figures/03_departamento_anio.png)

## Resultado principal hasta ahora: el modelo empata con la persistencia

Un modelo LightGBM global (uno por horizonte, común a los 18 departamentos) que aprende a corregir la persistencia con las semanas previas, la estación, el total nacional y los índices de El Niño **no supera a la persistencia** en 2015-2022:

| Método | WIS relativo a persistencia (IC 95 %) | Cobertura del intervalo 80 % | Veredicto |
|---|---|---|---|
| LightGBM con El Niño | 1,00 (0,95-1,06) | 79 % | empate |
| LightGBM sin El Niño | 0,98 (0,92-1,04) | 79 % | empate |

- Ningún horizonte muestra una diferencia significativa (Diebold-Mariano, p > 0,2).
- **El Niño no mejora el pronóstico a 1-4 semanas:** el modelo con los índices es 2 % peor que sin ellos (IC 1,00-1,04). Esto no dice que El Niño no influya en el dengue; dice que, con dos meses de rezago y a este horizonte, la información ya está en los casos recientes.
- El modelo gana en algunos años (2017 y 2022: 14-18 % menos error) y pierde en otros (2015 y 2018: 15-17 % más).
- Hiperparámetros sin ajustar y todas las configuraciones probadas anotadas en [docs/REGISTRO.md](docs/REGISTRO.md).

![Modelo frente a persistencia](reports/figures/07_modelo_wis_relativo.png)

![Piura con el modelo](reports/figures/09_modelo_ejemplo_piura.png)

## Líneas base: la vara que el modelo tiene que superar

En el periodo de desarrollo (2015-2022, 414 semanas de origen, 18 departamentos), con el escenario central de retraso de notificación:

| Línea base | WIS relativo a persistencia (IC 95 %) | Cobertura del intervalo 80 % |
|---|---|---|
| **Persistencia** (la última semana conocida se repite) | 1 (referencia) | 78 % |
| Media móvil de 4 semanas | 1,06 (1,03-1,09) | 76 % |
| Ingenuo estacional (misma semana del año anterior) | 1,87 (1,69-2,11) | 75 % |
| Climatología (semanas similares de años anteriores) | 2,01 (1,80-2,22) | 67 % |

- **La referencia es la persistencia**, elegida con una regla fijada antes de ver los resultados. El dengue de una semana se parece mucho al de las semanas anteriores; el ciclo estacional promedio, en cambio, pronostica mal porque cada año los brotes llegan con distinta fuerza y en distinto momento.
- **El retraso de notificación pesa.** Si se ignora (todas las semanas completas al instante), el error de la persistencia baja 22 %; con el escenario pesimista sube 13 %. Evaluar sin simular el retraso haría ver el pronóstico mejor de lo que sería en tiempo real.
- **Las filas repetidas no cambian las conclusiones:** sin ellas, la persistencia sigue siendo la mejor línea base y los WIS relativos cambian menos de 0,01.

![Líneas base por horizonte](reports/figures/04_lineas_base_wis_relativo.png)

![Ejemplo en Piura](reports/figures/06_ejemplo_piura.png)

## Diseño de la evaluación

Las decisiones de qué se pronostica, cómo se valida y con qué métricas se fijaron antes de entrenar cualquier modelo: [docs/DECISIONES.md](docs/DECISIONES.md). En resumen:

- Unidad: departamento y semana epidemiológica de inicio de síntomas.
- Líneas base: persistencia, media móvil, mismo periodo del año anterior y climatología.
- Métrica principal: WIS (puntuación de intervalos ponderada) relativo a la mejor línea base, con cobertura de los intervalos.
- Periodos: desarrollo 2015-2022, prueba de estrés con los brotes de 2023-2024 y 2025 como prueba final sellada.
- Retraso de notificación: en cada semana simulada el modelo no ve las 2 semanas más recientes y las 3 anteriores le llegan incompletas. Sin fechas de notificación, estos parámetros son supuestos; se reportan tres escenarios ([docs/CONTRATO.md](docs/CONTRATO.md)).
- Durante la auditoría se vieron los totales semanales nacionales de 2025; ningún método se ha evaluado en ese año.

## Hoja de ruta

| Versión | Contenido | Estado |
|---|---|---|
| v0.1.0 | Auditoría, diccionario de datos, tabla departamento × semana, decisiones previas | listo |
| v0.2.0 | Líneas base y sistema de evaluación | listo |
| v0.3.0 | Modelo con semanas previas e índices de El Niño, con intervalos | listo |
| v0.4.0 | Calibración, brotes 2023-2024, retraso de notificación y prueba final 2025 | pendiente |
| v1.0.0 | Dashboard interactivo y resultados | pendiente |

## Reproducir

Requiere [uv](https://docs.astral.sh/uv/) y Python 3.11.

```bash
uv sync --extra dev
uv run python scripts/reproducir.py --descargar   # descarga el CSV (~118 MB), verifica su SHA-256, audita, evalúa y prueba
uv run python scripts/reproducir.py --sin-crudo   # sin descargar: evalúa desde la tabla incluida en el repo
```

## Datos

Ministerio de Salud del Perú, Centro Nacional de Epidemiología, Prevención y Control de Enfermedades (CDC Perú). [Vigilancia Epidemiológica de dengue](https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiol%C3%B3gica-de-dengue), Plataforma Nacional de Datos Abiertos, versión del 21 de octubre de 2026. Licencia Open Data Commons Attribution (ODC-BY).

Índices de El Niño: NOAA NCEI, [ERSSTv5](https://www.ncei.noaa.gov/pub/data/cmb/ersst/v5/index/) (Niño 3.4 y Niño 1+2), dominio público. Copia fijada con SHA-256 en `data/external`.

El repositorio solo contiene agregados por departamento y semana; los registros individuales no se publican.

## Licencia

Código bajo licencia MIT.
