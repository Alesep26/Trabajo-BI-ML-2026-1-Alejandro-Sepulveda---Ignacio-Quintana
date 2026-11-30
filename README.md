# Pronóstico del precio eléctrico a corto plazo para proyectar costos de energía

Trabajo BI-ML 2026-1 · Machine Learning y Business Intelligence (4242012) · Universidad de Concepción

Profesores: Juan Carlos Caro y Sebastián Rodríguez

## Cómo revisar el trabajo

| Para | Abrir |
|---|---|
| Ver la solución funcionando | `Interfaz.html`, con doble clic. Se abre en cualquier navegador, sin instalar nada y sin internet |
| Revisar el análisis completo | `Trabajo BI-ML.ipynb`, que ya está ejecutado y muestra todas sus salidas |
| Leer el problema, las decisiones y los resultados | Este documento |

## Resumen

Quien compra electricidad a precio horario necesita saber cuánto le costará la energía de las próximas horas. Este trabajo construye un flujo completo, desde los datos crudos hasta una proyección del costo de las próximas 9 horas con su rango, y mide cuánto mejora frente a planificar con el precio del mercado diario o con reglas simples.

| Resultado en 2018, el año de prueba | Valor |
|---|---|
| Error del precio a 1 hora (MAE) | XGBoost 1,06 €/MWh · mejor regla simple 1,49 · mercado diario 8,86 |
| Error del precio a 9 horas (MAE) | XGBoost 2,77 €/MWh · mejor regla simple 4,95 · mercado diario 8,86 |
| Mejora sobre la mejor regla simple | 29 % a 1 hora (IC 95 %: 21 % a 37 %) y 44 % a 9 horas (IC 95 %: 33 % a 57 %) |
| Desviación media del costo de las próximas 9 horas, caso base de 10 MW | XGBoost 165 € (2,8 % del costo) · regla 295 € · mercado diario 776 € |
| Cobertura del rango del 80 % | Entre 78 % y 81 % según el horizonte, 78 % para el costo de 9 horas |

**Hallazgo principal:** la referencia correcta no es el mercado diario sino una regla simple, el mercado diario más el desvío de ahora. El modelo vale más mientras más lejos se pronostica, porque aprende cuánto dura una sorpresa del precio: traslada casi toda a la hora siguiente y cerca de la mitad a 6 y 9 horas, mientras la regla la traslada completa. El momento más difícil es el cambio de día, porque el desvío del mercado diario se mantiene dentro de un día y salta al siguiente.

## Problema y solución

**Problema.** Quien compra electricidad a precio horario tiene un costo que cambia hora a hora. El precio del mercado diario, que se publica el día anterior, no basta para planificar: se equivoca en promedio entre 9 y 11 €/MWh, casi todo por un sesgo sistemático.

**Pregunta.** ¿Qué tan bien se puede anticipar el precio de las próximas horas, cómo cambia esa capacidad según el plazo (1 a 9 horas) y cuánto mejora la proyección del costo de la energía frente a planificar con reglas simples?

**Solución.** Un flujo que cada hora toma los datos más recientes, pronostica el precio de las próximas 9 horas con un modelo para cada plazo y entrega el costo proyectado con un rango:

| Nivel | Pregunta | Herramienta |
|---|---|---|
| Descriptivo | ¿Cuánto cambia el precio en pocas horas y cuánto se equivoca el mercado diario? | ETL y análisis exploratorio |
| Predictivo | ¿Cuál será el precio dentro de 1 a 9 horas? | Un XGBoost por horizonte afinado con Optuna, comparado con reglas simples y regresión lineal |
| Planificación | ¿Cuánto costará la energía de las próximas horas y con qué margen? | Proyección del costo con rangos, función `proyectar(t)` e interfaz |

**Caso base:** un comprador con un consumo promedio de 10 MW, con la forma horaria de la demanda nacional. El consumo se toma como conocido, para que la diferencia entre lo proyectado y lo real dependa solo del precio. El comprador es pequeño y no mueve el precio.

**Ejemplo de uso.** Una cámara de frío que consume 10 MW revisa la proyección a las 08:00 del 20 de noviembre de 2018: las 9 horas siguientes costarán unos 7.715 €, con un rango entre 7.454 y 7.927 €, y la hora más cara será la de las 10:00. Con eso, finanzas reserva el monto y la planta deja para la tarde las tareas que puede mover. El costo real fue de 7.547 €. Con el mercado diario se habría subestimado, porque ese día marcaba entre 4 y 6 €/MWh menos que el precio real.

## Contenido de la carpeta

```
├── README.md                       Este documento
├── Trabajo BI-ML.ipynb             Flujo completo, de los datos crudos a la proyección de costos (ya ejecutado)
├── Interfaz.html                   Interfaz de la solución: se abre con doble clic
├── requirements.txt                Librerías y versiones usadas
├── datos/
│   ├── energy_dataset.csv          Datos crudos (Kaggle)
│   ├── base_analitica.csv          Base limpia, salida del ETL
│   ├── proyecciones_2018.csv       Proyecciones de 2018 por hora y horizonte, con su rango
│   └── resumen_modelos.json        Rangos, errores e hiperparámetros que usa la interfaz
├── modelos/
│   ├── optuna.db                   Estudio de Optuna, reanudable
│   └── xgboost_h1.ubj ... h9.ubj   Modelos de los 9 horizontes entrenados con todos los datos
├── figuras/                        Gráficos del notebook, para el informe y la presentación
└── codigo_interfaz/
    ├── app_proyeccion.py           La misma interfaz como aplicación en Streamlit
    ├── abrir_interfaz.bat          Abre esa aplicación con doble clic
    └── exportar_interfaz_html.py   Vuelve a generar Interfaz.html
```

## Cómo ejecutar

1. Instalar las dependencias: `pip install -r requirements.txt`.
2. Abrir `Trabajo BI-ML.ipynb` y ejecutar todas las celdas. Toma unos 5 minutos, porque reutiliza el estudio de Optuna guardado en `modelos/optuna.db`; si ese archivo se borra, la búsqueda se repite y toma unos 15 minutos.
3. Si se vuelve a ejecutar el notebook, `Interfaz.html` se actualiza con `python exportar_interfaz_html.py` desde la carpeta `codigo_interfaz`.

Con otro computador los resultados podrían variar levemente en los últimos decimales, por el paralelismo de XGBoost.

## Datos

Fuente: [Hourly energy demand generation and weather](https://www.kaggle.com/datasets/nicholasjhana/energy-consumption-generation-prices-and-weather), Kaggle, licencia CC0, sin datos personales. Se usa `energy_dataset.csv`: 35.064 horas de 2015 a 2018, con generación, demanda y pronósticos de ENTSO-E y precios de REE (huella SHA-256 `14cd13e020d87af0…`). El dataset trae además el clima de cinco ciudades; se probó como predictor en una etapa anterior y no mejoró el pronóstico, así que no se usa.

`precio_real` (`price actual`) es el target. `precio_op` (`price day ahead`) es el precio del mercado diario, que se publica el día anterior. El precio real incluye además servicios de ajuste, pagos por capacidad y otros componentes, por lo que entre ambos hay una diferencia sistemática.

**Tratamiento de la base (sección 2 del notebook):** se usan 12 de las 29 columnas; las horas se convierten a la hora de España pasando por UTC, conservando los días de 23 y 25 horas; los faltantes (143 valores en 46 filas) y los ceros imposibles (16) de las mediciones se rellenan con el último valor conocido, sin mirar el futuro; y toda carga debe cumplir un contrato de datos de 6 reglas antes de guardarse.

## Arquitectura

![Arquitectura de la solución](figuras/arquitectura.png)

## Usuarios

| Usuario | Qué necesita | Qué recibe | Frecuencia |
|---|---|---|---|
| Encargado de compras de energía | Anticipar el costo de las próximas horas y detectar horas caras | Precio y costo proyectados de 1 a 9 horas, con rango (`proyectar` y la interfaz) | Cada hora |
| Finanzas y control de gestión | Proyectar flujos y explicar desviaciones | Costo proyectado frente al real (CSV de proyecciones) | Diaria y semanal |
| Gerencia | Saber si la herramienta mejora la planificación | Error y desviación de cada horizonte (interfaz y figuras) | Mensual o trimestral |
| Analista de datos | Mantener el pipeline funcionando | Contrato de datos, prueba de fuga, monitoreo y reentrenamiento | Trimestral o ante una alarma |

## Riesgos de datos

| Riesgo | Qué podría pasar | Cómo se maneja |
|---|---|---|
| Fuga de información | Con rezagos de pocas horas es fácil usar sin querer un dato del futuro | Regla de disponibilidad, prueba automática de fuga y brecha de h horas en la validación |
| Retraso en la publicación del precio real | Si se conoce más tarde de lo supuesto, el error real sería mayor | Supuesto declarado. La curva por horizonte muestra cuánto empeora con cada hora de retraso |
| Evaluación optimista | Ajustar el modelo mirando el año de prueba | Decisiones congeladas con datos hasta 2017 y 2018 evaluado una sola vez |
| Datos faltantes, atrasados o erróneos | No se puede proyectar, o entran valores imposibles | Contrato de datos, relleno sin mirar el futuro y regla de respaldo con el mercado diario corregido |
| Cambio de hora | Horas repetidas o inexistentes alteran los rezagos | Horizontes en horas reales vía UTC y prueba de fuga en los cambios de hora |
| Cambio del mercado | El modelo se degrada en silencio | Monitoreo frente a la regla simple y reentrenamiento trimestral |
| Mala interpretación del rango | Leer el rango del 80 % como una garantía | Se informa su cobertura real en 2018, también por mes |
| Reproducibilidad, licencia y privacidad | Un resultado no se puede repetir, o se usan mal los datos | Huella SHA-256, semilla fija y versiones en `requirements.txt`. El dataset es CC0 y sin datos personales |

## Resultados

![Error según el horizonte](figuras/error_por_horizonte.png)

**Pronóstico del precio.** Validación en 2017 con 4 folds trimestrales y prueba en 2018, ambas con reentrenamiento cada trimestre. 2018 se evaluó una sola vez, con todas las decisiones ya congeladas. MAE en €/MWh.

| Modelo | 1 h | 3 h | 6 h | 9 h |
|---|---|---|---|---|
| Mercado diario | 8,86 | 8,86 | 8,86 | 8,86 |
| Persistencia (precio de ahora) | 2,26 | 5,71 | 8,45 | 8,37 |
| Mercado diario + desvío de ahora (mejor regla) | 1,49 | 3,21 | 4,57 | 4,95 |
| Regresión lineal | 1,42 | 2,78 | 3,48 | 3,65 |
| **XGBoost (Optuna)** | **1,06** | **2,01** | **2,61** | **2,77** |
| XGBoost en la validación de 2017 | 1,05 | 1,93 | 2,44 | 2,69 |

**Proyección del costo de las próximas 9 horas** (caso base de 10 MW, cada hora de 2018, costo real medio de 5.883 €):

| Método | Desviación media absoluta | Como % del costo | Percentil 90 | Sesgo |
|---|---|---|---|---|
| Mercado diario | 776 € | 13,2 % | 1.514 € | -560 € |
| Persistencia | 520 € | 8,8 % | 1.187 € | -61 € |
| Mercado diario + desvío de ahora | 295 € | 5,0 % | 800 € | -3 € |
| **XGBoost** | **165 €** | **2,8 %** | **420 €** | **1 €** |

**Otros resultados.** A todo plazo lo que más pesa es la regla (mercado diario y desvío de ahora), y a 9 horas gana peso la forma esperada del día. El rango del 80 % cubrió cerca de un 79 % de las veces en el año, pero un 67 % en marzo y un 91 % en julio. El monitoreo no dio alarmas en 2018.

**Recomendación.** Proyectar el costo de las próximas horas con el modelo y no con el mercado diario, sobre todo a 3 o más horas. Si no es posible mantener un modelo, la regla "mercado diario + desvío de ahora" ya reduce a menos de la mitad la desviación del mercado diario. Planificar con el rango del 80 %, con más holgura en invierno y al comienzo de la primavera.

**Limitaciones.** Hay un solo año de prueba. Se supone que el precio real de cada hora se conoce al terminar esa hora, y que la eólica y la solar previstas se conocen desde las 18:00 del día anterior; ninguno de los dos se pudo comprobar. El consumo se tomó como conocido. Los rangos no se adaptan a la volatilidad del momento. Los datos terminan en 2018.

## Decisiones técnicas y metodológicas

| # | Decisión | Por qué | Evidencia |
|---|---|---|---|
| 1 | No usar el clima de las cinco ciudades | Se probó en una etapa anterior y no mejoró el pronóstico de forma consistente | Historial, versión 2.0 |
| 2 | Contar los horizontes en horas reales, convirtiendo por UTC | En los cambios de hora "dentro de 6 horas" sigue siendo 6 horas después | Notebook 2.2 |
| 3 | Rellenar las mediciones faltantes y los ceros con el último valor conocido | Son predictores, y es la imputación más simple que no mira el futuro | Notebook 2.2 |
| 4 | Fijar qué se conoce al terminar la hora t, con la hora de publicación de cada pronóstico | Con horizontes de pocas horas un dato de una hora después ya es fuga | Notebook 4 y prueba de fuga |
| 5 | Si la eólica y la solar del día siguiente aún no se publican, usar las de la misma hora del día anterior | El reglamento fija las 18:00, y afecta a 8 y 9 horas desde las 15:00 y 16:00 | Notebook 4 |
| 6 | Una tabla por horizonte indexada por la hora objetivo | Todos los horizontes se comparan sobre las mismas horas y el mismo target | Notebook 4 |
| 7 | Agregar si la hora objetivo es de otro día y el desvío del día en curso | El desvío salta al cambiar de día: a 1 hora, 1,40 €/MWh dentro del día y 5,12 al empezar uno nuevo | Notebook 3.3 |
| 8 | Validar con 4 folds trimestrales de 2017 y una brecha de h horas | El modelo de cada fold solo aprende de precios ya conocidos al pronosticar | Notebook 5.1 |
| 9 | Usar como referencia la regla "mercado diario + desvío de ahora" | Es la mejor regla simple en todos los horizontes | Notebook 3.3 y 5.1 |
| 10 | Entrenar XGBoost como una corrección de esa regla | Tiene entre un 14 % y un 27 % menos error que predecir el precio directo | Notebook 5.1 |
| 11 | Afinar con Optuna una sola vez, a 6 horas, y usar esos hiperparámetros en los 9 horizontes | Da casi el mismo resultado que afinar cada horizonte por separado, con una sola búsqueda | Notebook 5.2 y 5.3 |
| 12 | Reentrenar cada trimestre | Baja el error en todos los horizontes y toma segundos | Notebook 6.1 |
| 13 | Rangos con los cuantiles 10 y 90 de los errores de validación, y el del total calculado directo | Los errores de horas vecinas van en la misma dirección y no se pueden sumar los rangos | Notebook 8.1 |
| 14 | Bootstrap de semanas completas | El desvío dura más de un día | Notebook 6.1 |
| 15 | Importancia por permutación de días completos, y PDP moviendo juntos el precio y el desvío | Para no crear días ni horas imposibles | Notebook 7.1 y 7.3 |

Todas las decisiones de modelación se tomaron con datos hasta 2017 y quedaron registradas en la sección 5.4 del notebook antes de evaluar en 2018.

## Cambios respecto del plan de trabajo

| El plan decía | Qué se hizo | Por qué |
|---|---|---|
| Comparar predecir el precio o predecir su desvío respecto del mercado diario | Se agregó corregir la mejor regla, que fue lo mejor | Es la idea del boosting y aprovecha la mejor referencia |
| Random forest y XGBoost, cada uno afinado con Optuna en cada horizonte clave | Se hizo en la versión 2.0; la versión final deja solo XGBoost con una búsqueda | El random forest nunca superó a XGBoost, y los resultados no cambian |
| Clima observado como predictor, si aporta | Se probó y no entra | No mejora de forma consistente |
| Intervalos por bootstrap de días | Bootstrap de semanas completas | Días sueltos darían intervalos demasiado angostos |
| No estaba en el plan | Variable `otro_dia`, desvío del día en curso y regla de publicación de la eólica y la solar | Las mostró el análisis descriptivo y la regla de disponibilidad |
| Interfaz, si alcanzaba el tiempo | Interfaz que se abre con doble clic y permite elegir cuántas horas proyectar, de 1 a 9; también como aplicación en Streamlit | Sirve como prototipo y como demo de la solución |

## Cumplimiento de los objetivos

| Objetivo del trabajo | Dónde se cumple |
|---|---|
| Conceptualizar un problema o necesidad | Notebook, sección 1 |
| Conceptualizar una solución y sus herramientas | Notebook, secciones 1 y 9.3 |
| Estrategia multietapa: de lo descriptivo a un prototipo | Notebook, secciones 2 a 8, e interfaz |
| Solución como paquete de herramientas y flujo | Notebook, secciones 8 y 9, la interfaz y la tabla siguiente |
| Reflexión final y defensa de la solución | Notebook, sección 10 |

| Ítem de la rúbrica | Dónde se cumple |
|---|---|
| Manejo de pipeline, bases de datos y decisiones | Notebook, secciones 2 a 5, y este documento |
| Claridad del problema y la solución | Notebook, sección 1, y este documento |
| Esquema de arquitectura BI/BA | Notebook, sección 9.3, y este documento |
| Usuarios y manejo de riesgos de datos | Notebook, sección 9.4, y este documento |
| Presentación con demo | Notebook, sección 8.2 (`proyectar`), e `Interfaz.html` |

**Paquete de herramientas.**

| Herramienta | Qué hace |
|---|---|
| `validar_base` | Contrato de datos: detiene una carga con problemas |
| `construir_variables` | Construye las variables conocidas al terminar la hora t, para cualquier horizonte |
| `lo_conocido_en` y `hay_fuga` | Recortan la base a lo que se conoce en una hora y comprueban que ninguna variable mire el futuro |
| `predecir_por_folds` | Reentrena y predice con ventana expansiva y brecha de h horas |
| `Correccion` | Modelo que corrige una regla y devuelve directamente el precio |
| `proyectar` y `revisar_proyeccion` | Precio y costo de las próximas 1 a 9 horas, con rango y regla de respaldo, y su comparación con lo ocurrido |
| `Interfaz.html` y `app_proyeccion.py` | Interfaz: proyección de 1 a 9 horas, predicción frente a real por horizonte y desempeño en 2018 |

**Flujo de mantenimiento.** Cada hora: cargar los datos nuevos, validar con el contrato y ejecutar `proyectar`. Cada día: actualizar el monitoreo con los precios ya conocidos. Cada trimestre, o ante una alarma: reentrenar los 9 modelos. Cada año, o ante un cambio del mercado: repetir la búsqueda de Optuna, recalcular los rangos y revisar los supuestos.

## Historial de versiones

| Versión | Fecha | Cambios |
|---|---|---|
| 0.1 a 0.6 | 2026-11-04 | Plan de trabajo, ETL, variables, modelos, evaluación y explicabilidad del primer enfoque |
| 1.0 | 2026-11-04 | Primer enfoque: pronóstico del precio del día siguiente para que una planta con consumo flexible eligiera sus horas de consumo |
| 2.0 | 2026-11-29 | Cambio de enfoque: pronóstico del precio de 1 a 9 horas y proyección del costo de energía de un comprador a precio horario. Versión extendida, con random forest, clima observado y una búsqueda de Optuna por horizonte |
| 3.0 | 2026-11-29 | Versión final: se simplifica la 2.0 con una sola búsqueda de Optuna para los 9 horizontes, sin random forest ni clima, y con los mismos resultados. Interfaz que se abre sin instalar nada |

## Referencias

- Jhana, N. (2019). *Hourly energy demand generation and weather* [dataset]. Kaggle. https://www.kaggle.com/datasets/nicholasjhana/energy-consumption-generation-prices-and-weather
- Unión Europea (2013). Reglamento (UE) 543/2013 de la Comisión, arts. 6, 12, 14 y 16.
- BOE (2013). Resolución de 1 de agosto de 2013, de la Secretaría de Estado de Energía, reglas de funcionamiento del mercado diario e intradiario. BOE núm. 190.
- Red Eléctrica de España. *Servicios de ajuste e intercambios internacionales: avance 2018*.
- Weron, R. (2014). Electricity price forecasting: a review of the state-of-the-art with a look into the future. *International Journal of Forecasting* 30(4), 1030–1081.
- Ben Taieb, S., Bontempi, G., Atiya, A. F. & Sorjamaa, A. (2012). A review and comparison of strategies for multi-step ahead time series forecasting based on the NN5 forecasting competition. *Expert Systems with Applications* 39(8), 7067–7083.
- James, G., Witten, D., Hastie, T., Tibshirani, R. & Taylor, J. (2023). *An Introduction to Statistical Learning with Applications in Python*. Springer.
- Chen, T. & Guestrin, C. (2016). XGBoost: a scalable tree boosting system. *Proc. KDD '16*, 785–794.
- Akiba, T., Sano, S., Yanase, T., Ohta, T. & Koyama, M. (2019). Optuna: a next-generation hyperparameter optimization framework. *Proc. KDD '19*, 2623–2631.
- Kaufman, S., Rosset, S., Perlich, C. & Stitelman, O. (2012). Leakage in data mining: formulation, detection, and avoidance. *ACM TKDD* 6(4), art. 15.
- Lundberg, S. M. & Lee, S.-I. (2017). A unified approach to interpreting model predictions. *NeurIPS* 30, 4765.
- Molnar, C. (2022). *Interpretable Machine Learning*, 2.ª ed.
- Sharda, R., Delen, D. & Turban, E. (2015). *Business Intelligence and Analytics: Systems for Decision Support*, 10.ª ed. Pearson.

La lista completa está en la sección 11 del notebook.
