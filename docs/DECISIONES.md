# Decisiones fijadas antes de modelar

Este documento se escribió en la v0.1.0, antes de entrenar cualquier modelo. Si una decisión cambia después, el cambio se anota al final con su fecha y su motivo, sin borrar la versión original.

## 1. Qué se pronostica

- **Variable:** casos de dengue notificados (confirmados, probables y sospechosos) por departamento y **semana epidemiológica de inicio de síntomas**.
- Se usa el total y no solo los confirmados porque la proporción de probables cambia por épocas de vigilancia (de 47-94 % antes de 2009 a casi 0 % en 2009-2014 y a 1-2 % desde 2023; ver `docs/DATOS.md`). Modelar solo confirmados mezclaría cambios de clasificación con cambios en la transmisión.
- Es un pronóstico de **casos notificados**, no de infecciones: depende de la búsqueda de casos, el acceso a servicios y la capacidad de laboratorio.

## 2. Unidades

- Los 18 departamentos que cumplen el criterio de señal (al menos 500 casos y casos en al menos 8 años entre 2010 y 2022): Piura, Loreto, Ucayali, Madre de Dios, San Martín, Tumbes, Ica, Junín, La Libertad, Cajamarca, Cusco, Lambayeque, Amazonas, Ayacucho, Huánuco, Áncash, Lima y Pasco.
- Quedan fuera Puno, Callao, Arequipa y Moquegua (menos de 200 casos en 2010-2022). Sus casos se mantienen en la tabla publicada.
- Ica, Ayacucho y Cusco casi no tenían casos antes de 2011-2015 y Lima tuvo años sin casos: el dengue se extendió a zonas nuevas durante el periodo. El modelo tiene que funcionar con departamentos cuya serie empieza en cero, y la evaluación se reporta también por departamento.
- No se pronostica por distrito: la mayoría de distritos tiene semanas sin casos y la serie sería sobre todo ruido.

## 3. Horizonte y momento del pronóstico

- En cada semana de origen *t* se usan solo los datos hasta *t* y se pronostican las semanas *t+1* a *t+4*.
- Cada pronóstico es una distribución, resumida en 23 cuantiles (0,01; 0,025; 0,05; 0,10; ...; 0,95; 0,975; 0,99), el formato de los centros de pronóstico colaborativo de enfermedades infecciosas.

## 4. Datos de entrenamiento y periodos de evaluación

- **Entrenamiento desde 2010.** Desde ese año la clasificación clínica es la actual (con y sin signos de alarma) y los probables son marginales. 2000-2009 solo se usa en la descripción.
- **Origen móvil con ventana expansiva:** el modelo se reentrena al inicio de cada año con todo lo anterior y pronostica cada semana de ese año.
- **Desarrollo, 2015-2022:** aquí se eligen variables e hiperparámetros.
- **Prueba de estrés, 2023-2024:** los dos mayores brotes de la serie (más de 250 000 casos cada año). Se evalúa una vez, con el modelo ya elegido, y se reporta aparte.
- **Prueba final sellada, 2025:** no se mira hasta la v0.4.0 y se evalúa una sola vez.

## 5. Líneas base (obligatorias)

1. **Persistencia:** la semana siguiente es igual a la última observada.
2. **Media móvil:** promedio de las últimas 4 semanas.
3. **Ingenuo estacional:** el valor de la misma semana del año anterior.
4. **Climatología:** distribución histórica de esa semana del año en el departamento.

Los intervalos de las líneas base salen de la distribución de sus errores pasados, sin mirar el periodo evaluado.

## 6. Métricas

- **Principal:** WIS (puntuación de intervalos ponderada) sobre log(casos + 1), para que Piura no domine el promedio. Se reporta como **WIS relativo** frente a la mejor línea base, con media geométrica entre departamentos, por horizonte.
- **Secundarias:** WIS en casos, error absoluto de la mediana y cobertura empírica de los intervalos del 50 %, 80 % y 95 %.
- **Semanas altas:** una semana es alta si supera el percentil 90 de las semanas del departamento en los datos de entrenamiento disponibles en el origen. Se reporta el área bajo la curva precisión-sensibilidad (v0.4.0).
- **Criterio de éxito:** WIS relativo menor que 1 frente a la mejor línea base en el periodo de desarrollo. El proyecto se publica aunque el modelo no lo cumpla.

## 7. Covariables

- v1.0.0 solo usa el **índice oceánico El Niño (ONI)** de la NOAA, que es mensual. En la semana de origen se usa el valor de dos meses antes, para no usar información que aún no estaba publicada.
- Clima (ERA5) y población (INEI) quedan para la v1.1.

## 8. Retraso de notificación

- La semana registrada es la de inicio de síntomas, así que las últimas semanas de cualquier corte están incompletas hasta que llegan las notificaciones tardías.
- El archivo usado se modificó en el portal el 21 de octubre de 2026, más de 40 semanas después del fin de 2025. Aun así, las últimas 8 semanas de 2025 se marcan como provisionales y la v0.4.0 repite la evaluación sin ellas.
- En la v0.4.0 se simula un corte truncado para medir cuánto empeora el pronóstico si las últimas semanas llegan incompletas.

## 9. Privacidad y uso responsable

- El repositorio solo contiene agregados por departamento y semana. Las columnas de detalle se ocultan cuando tienen entre 1 y 4 casos.
- No se publican mapas por distrito ni rankings de departamentos o DIRESAs: las diferencias en casos también reflejan diferencias en vigilancia.
- Es un ejercicio de pronóstico retrospectivo y no un sistema de alerta. No es un producto oficial del MINSA.

## 10. Lo que este proyecto no afirmará

- Que El Niño o el clima causan los brotes: solo se mide si mejoran el pronóstico.
- Que el pronóstico sirve para tomar decisiones operativas: eso requeriría definir una decisión, su costo y una evaluación prospectiva.
- Nada sobre departamentos sin casos suficientes.

## Cambios posteriores

- 2026-12-17: los índices de El Niño cambian de fuente y se agrega Niño 1+2. Detalle y motivo en `docs/CONTRATO.md`.
