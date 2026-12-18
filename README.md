# Pronóstico semanal de dengue por departamento en el Perú

**Estado: en construcción (v0.1.0, auditoría de datos).** Todavía no hay modelo ni resultados de pronóstico.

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

## Diseño de la evaluación

Las decisiones de qué se pronostica, cómo se valida y con qué métricas se fijaron antes de entrenar cualquier modelo: [docs/DECISIONES.md](docs/DECISIONES.md). En resumen:

- Unidad: departamento y semana epidemiológica de inicio de síntomas.
- Líneas base: persistencia, media móvil, mismo periodo del año anterior y climatología.
- Métrica principal: WIS (puntuación de intervalos ponderada) relativo a la mejor línea base, con cobertura de los intervalos.
- Periodos: desarrollo 2015-2022, prueba de estrés con los brotes de 2023-2024 y 2025 como prueba final sellada.

## Hoja de ruta

| Versión | Contenido | Estado |
|---|---|---|
| v0.1.0 | Auditoría, diccionario de datos, tabla departamento × semana, decisiones previas | listo |
| v0.2.0 | Líneas base y sistema de evaluación | pendiente |
| v0.3.0 | Modelo con semanas previas e índice El Niño, con intervalos | pendiente |
| v0.4.0 | Calibración, brotes 2023-2024, retraso de notificación y prueba final 2025 | pendiente |
| v1.0.0 | Dashboard interactivo y resultados | pendiente |

## Reproducir

Requiere [uv](https://docs.astral.sh/uv/) y Python 3.11.

```bash
uv sync --extra dev
uv run python scripts/reproducir.py --descargar   # descarga el CSV (~118 MB), verifica su SHA-256, audita y prueba
```

## Datos

Ministerio de Salud del Perú, Centro Nacional de Epidemiología, Prevención y Control de Enfermedades (CDC Perú). [Vigilancia Epidemiológica de dengue](https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiol%C3%B3gica-de-dengue), Plataforma Nacional de Datos Abiertos, versión del 21 de octubre de 2026. Licencia Open Data Commons Attribution (ODC-BY).

El repositorio solo contiene agregados por departamento y semana; los registros individuales no se publican.

## Licencia

Código bajo licencia MIT.
