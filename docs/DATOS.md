# Diccionario de datos

Generado por `scripts/auditar.py`. No editar a mano.

## Procedencia

| Campo | Valor |
|---|---|
| Conjunto | Vigilancia Epidemiológica de dengue |
| Publicador | Ministerio de Salud (MINSA), Centro Nacional de Epidemiología, Prevención y Control de Enfermedades (CDC Perú); datos de la Red Nacional de Epidemiología (RENACE) |
| Página | https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiol%C3%B3gica-de-dengue |
| Archivo | [datos_abiertos_vigilancia_dengue_2000_2025_0.csv](https://www.datosabiertos.gob.pe/sites/default/files/datos_abiertos_vigilancia_dengue_2000_2025_0.csv) |
| Licencia | Open Data Commons Attribution License (ODC-BY) |
| Fecha de modificación en el portal | 2026-10-21 |
| Fecha de descarga | 2026-12-16 |
| SHA-256 | `7865e8b2f5a7aef1e8dce159444891f2c2e59b311d574f28c55aaca5a9abb8ba` |

El portal indica que los datos son provisionales y se actualizan de forma periódica.

## Estructura

- Filas: 1 065 274 (un registro por caso notificado). Años 2000-2025.
- 23 departamentos y 662 distritos con al menos un caso.
- Llave: no hay identificador de caso. Filas idénticas en todas las columnas: 148 787. No se eliminan: sin identificador no se puede distinguir un duplicado de dos personas con la misma localidad, edad, sexo y semana, algo esperable en grandes brotes urbanos. Se concentran en los años de brote (columna "% filas repetidas"); la v0.4.0 mide cuánto cambian los resultados si se eliminan.
- Edades mayores de 110 años (error de digitación, se dejan sin edad): 14. La edad no se usa en el pronóstico.
- Registros con una Ñ dañada en el nombre geográfico (se reparan): 43 296.
- Ubigeos con más de un nombre de departamento, provincia o distrito: 0.
- Casos con semana 53 en años de 52 semanas (se pasan a la semana 52): 81.

| Columna | Significado | % vacíos |
|---|---|---|
| `departamento` | Departamento del lugar probable de infección | 0.00 |
| `provincia` | Provincia | 0.00 |
| `distrito` | Distrito | 0.00 |
| `localidad` | Localidad o centro poblado (no se publica) | 5.06 |
| `enfermedad` | Clasificación clínica: sin signos de alarma, con signos de alarma, grave | 0.00 |
| `ano` | Año epidemiológico | 0.00 |
| `semana` | Semana epidemiológica de inicio de síntomas (1-52 o 53) | 0.00 |
| `diagnostic` | Código CIE-10 (A97.0, A97.1, A97.2) | 0.00 |
| `tipo_dx` | Tipo de diagnóstico: C confirmado, P probable, S sospechoso | 0.00 |
| `diresa` | Código de la DIRESA/GERESA que notifica | 0.00 |
| `ubigeo` | Código INEI del distrito | 0.00 |
| `localcod` | Código de la localidad probable de infección (no se publica) | 14.05 |
| `edad` | Edad en la unidad de tipo_edad (no se publica a nivel individual) | 0.00 |
| `tipo_edad` | Unidad de la edad: A años, M meses, D días | 0.00 |
| `sexo` | M masculino, F femenino (no se publica a nivel individual) | 0.00 |

## Cobertura por año

| Año | Casos | % probables | % con signos de alarma | % graves | Departamentos | Distritos | Semanas del año | Casos en semana 53 | % filas repetidas |
|---|---|---|---|---|---|---|---|---|---|
| 2000 | 5 557 | 83.9 | 0.0 | 0.00 | 11 | 90 | 52 | 0 | 6.7 |
| 2001 | 23 526 | 93.9 | 0.0 | 1.06 | 14 | 181 | 52 | 0 | 13.2 |
| 2002 | 8 086 | 74.3 | oculto | 0.17 | 15 | 143 | 52 | 0 | 8.6 |
| 2003 | 3 349 | 84.8 | 0.0 | 0.45 | 12 | 108 | 53 | 27 | 3.0 |
| 2004 | 9 547 | 82.7 | 0.0 | 0.36 | 13 | 165 | 52 | 0 | 7.6 |
| 2005 | 5 640 | 56.6 | 0.0 | 0.27 | 16 | 161 | 52 | 0 | 5.0 |
| 2006 | 4 022 | 69.7 | 0.0 | oculto | 14 | 141 | 52 | 0 | 5.1 |
| 2007 | 6 344 | 56.4 | 0.0 | 0.55 | 15 | 159 | 52 | 0 | 8.6 |
| 2008 | 12 824 | 47.3 | 0.0 | 0.27 | 14 | 149 | 53 | 380 | 12.0 |
| 2009 | 13 407 | 0.1 | 0.0 | 0.08 | 15 | 189 | 52 | 81 | 11.6 |
| 2010 | 16 842 | 0.0 | 0.8 | 0.23 | 14 | 169 | 52 | 0 | 10.8 |
| 2011 | 28 084 | 0.0 | 12.5 | 0.63 | 15 | 183 | 52 | 0 | 39.2 |
| 2012 | 28 505 | oculto | 17.1 | 0.70 | 16 | 222 | 52 | 0 | 16.5 |
| 2013 | 13 091 | oculto | 26.6 | 0.55 | 18 | 196 | 52 | 0 | 5.7 |
| 2014 | 17 234 | 0.1 | 24.4 | 0.53 | 16 | 210 | 53 | 232 | 6.8 |
| 2015 | 35 816 | oculto | 17.6 | 0.34 | 18 | 230 | 52 | 0 | 5.0 |
| 2016 | 25 160 | 10.2 | 13.4 | 0.49 | 18 | 249 | 52 | 0 | 6.2 |
| 2017 | 68 290 | 13.2 | 11.2 | 0.34 | 19 | 329 | 52 | 0 | 14.1 |
| 2018 | 4 698 | 28.1 | 23.6 | 1.36 | 19 | 179 | 52 | 0 | 2.4 |
| 2019 | 15 287 | 16.4 | 19.3 | 1.03 | 19 | 246 | 52 | 0 | 7.1 |
| 2020 | 47 932 | 23.8 | 12.3 | 0.47 | 19 | 338 | 53 | 1183 | 9.7 |
| 2021 | 44 791 | 10.9 | 8.4 | 0.29 | 21 | 422 | 52 | 0 | 5.2 |
| 2022 | 63 217 | 10.4 | 12.2 | 0.34 | 20 | 446 | 52 | 0 | 6.3 |
| 2023 | 256 641 | 2.0 | 11.3 | 0.40 | 20 | 540 | 52 | 0 | 13.9 |
| 2024 | 271 531 | 1.5 | 9.6 | 0.27 | 22 | 561 | 52 | 0 | 21.1 |
| 2025 | 35 853 | 0.6 | 17.4 | 0.52 | 20 | 433 | 53 | 337 | 5.7 |

La clasificación "con signos de alarma" aparece desde 2010 (clasificación de la OMS de 2009); antes los casos se registraban como clásicos o graves. La proporción de probables cambia por épocas de vigilancia, por eso el pronóstico usa el total de casos notificados.

## Departamentos con señal suficiente

Criterio fijado antes de modelar: al menos 500 casos y casos en al menos 8 años entre 2010 y 2022.

| Departamento | Casos 2010-2022 | Años con casos | Con señal |
|---|---|---|---|
| PIURA | 103 281 | 13 | sí |
| LORETO | 69 103 | 13 | sí |
| UCAYALI | 35 928 | 13 | sí |
| MADRE DE DIOS | 29 182 | 13 | sí |
| SAN MARTIN | 23 686 | 13 | sí |
| TUMBES | 22 318 | 13 | sí |
| ICA | 21 324 | 8 | sí |
| JUNIN | 17 695 | 13 | sí |
| LA LIBERTAD | 14 745 | 13 | sí |
| CAJAMARCA | 14 303 | 13 | sí |
| CUSCO | 10 472 | 11 | sí |
| LAMBAYEQUE | 9 879 | 13 | sí |
| AMAZONAS | 8 929 | 13 | sí |
| AYACUCHO | 8 889 | 9 | sí |
| HUANUCO | 7 593 | 13 | sí |
| ANCASH | 6 063 | 10 | sí |
| LIMA | 3 474 | 12 | sí |
| PASCO | 1 870 | 12 | sí |
| PUNO | 179 | 8 | no |
| CALLAO | 26 | 4 | no |
| AREQUIPA | 7 | 1 | no |
| MOQUEGUA | 1 | 1 | no |

## Tabla publicada

`data/processed/panel_departamento_semana.parquet`: una fila por departamento y semana epidemiológica, con ceros explícitos. `casos` es el total notificado (confirmados, probables y sospechosos) y `casos_sin_repetidos` el mismo total sin las filas idénticas (para el análisis de sensibilidad). Las columnas de detalle (`confirmados`, `probables`, `con_signos`, `graves`) se ocultan cuando tienen entre 1 y 4 casos. Si el porcentaje anual nacional de una de esas columnas permitiría deducir una celda oculta, ese porcentaje aparece como "oculto" (supresión complementaria). El repositorio no contiene registros individuales.
