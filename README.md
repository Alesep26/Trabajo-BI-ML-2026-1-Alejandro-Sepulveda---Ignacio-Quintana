# Pronóstico del precio eléctrico a corto plazo para proyectar costos de energía

Trabajo BI-ML 2026-1 · Machine Learning y Business Intelligence (4242012) · Universidad de Concepción

Ignacio Quintana - Alejandro Sepulveda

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

**Hallazgo principal:** la referencia correcta no es el mercado diario sino una regla simple, el mercado diario más el desvío de ahora. El modelo vale más mientras más lejos se pronostica, porque aprende cuánto dura una sorpresa del precio, donde se traslada casi toda a la hora siguiente y cerca de la mitad a 6 y 9 horas, mientras la regla la traslada completa. El momento más difícil es el cambio de día, porque el desvío del mercado diario se mantiene dentro de un día y salta al siguiente.

## Problema y solución

**Problema.** Quien compra electricidad a precio horario tiene un costo que cambia hora a hora. El precio del mercado diario, que se publica el día anterior, no basta para planificar, debido a que este se equivoca en promedio entre 9 y 11 €/MWh, casi todo por un sesgo sistemático.

**Pregunta.** ¿Qué tan bien se puede anticipar el precio de las próximas horas, cómo cambia esa capacidad según el plazo (1 a 9 horas) y cuánto mejora la proyección del costo de la energía frente a planificar con reglas simples?

**Solución.** Un flujo que cada hora toma los datos más recientes, pronostica el precio de las próximas 9 horas con un modelo para cada plazo y entrega el costo proyectado con un rango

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

## Datos

Fuente: [Hourly energy demand generation and weather](https://www.kaggle.com/datasets/nicholasjhana/energy-consumption-generation-prices-and-weather), Kaggle, licencia CC0, sin datos personales. Se usa `energy_dataset.csv`: 35.064 horas de 2015 a 2018, con generación, demanda y pronósticos de ENTSO-E y precios de REE (huella SHA-256 `14cd13e020d87af0…`). El dataset trae además el clima de cinco ciudades; se probó como predictor en una etapa anterior y no mejoró el pronóstico, así que no se usa.

`precio_real` (`price actual`) es el target. `precio_op` (`price day ahead`) es el precio del mercado diario, que se publica el día anterior. El precio real incluye además servicios de ajuste, pagos por capacidad y otros componentes, por lo que entre ambos hay una diferencia sistemática.

**Tratamiento de la base (sección 2 del notebook):** se usan 12 de las 29 columnas; las horas se convierten a la hora de España pasando por UTC, conservando los días de 23 y 25 horas; los faltantes (143 valores en 46 filas) y los ceros imposibles (16) de las mediciones se rellenan con el último valor conocido, sin mirar el futuro; y toda carga debe cumplir un contrato de datos de 6 reglas antes de guardarse.

## Posibles usuarios de esta solucion

| Usuario | Qué necesita | Qué recibe | Frecuencia |
|---|---|---|---|
| Encargado de compras de energía | Anticipar el costo de las próximas horas y detectar horas caras | Precio y costo proyectados de 1 a 9 horas, con rango (`proyectar` y la interfaz) | Cada hora |
| Finanzas y control de gestión | Proyectar flujos y explicar desviaciones | Costo proyectado frente al real (CSV de proyecciones) | Diaria y semanal |
| Gerencia | Saber si la herramienta mejora la planificación | Error y desviación de cada horizonte (interfaz y figuras) | Mensual o trimestral |
| Analista de datos | Mantener el pipeline funcionando | Contrato de datos, prueba de fuga, monitoreo y reentrenamiento | Trimestral o ante una alarma |

## Arquitectura

![Arquitectura de la solución](figuras/arquitectura.png)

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

**Otros resultados.** A todo plazo lo que más pesa es la regla (mercado diario y desvío de ahora), y a 9 horas gana peso la forma esperada del día. El rango del 80 % cubrió cerca de un 79 % de las veces en el año, pero un 67 % en marzo y un 91 % en julio. 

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
