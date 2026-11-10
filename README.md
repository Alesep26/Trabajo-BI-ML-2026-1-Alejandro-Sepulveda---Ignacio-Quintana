# Trabajo-BI-ML-2026-1-Alejandro-Sepulveda---Ignacio-Quintana
Repositorio preliminar para la realizacion del Trabajo Semestral de la asignatura Machine Learning and Buisness Intelligence

Como propuesta inicial, se busca usar las bases de datos acerca de el estado del clima local en distintas ciudades de España, junto con las caracteristicas del mercado de energia, con la finalidad de crear un modelo predictivo del precio de la energia en este pais, con actualizaciones de esta de manera horaria

Como primer paso, se extrajo los datos de las bases de datos que se utilizaran, denominados energy_dataset y weather_features que son registros de datos acerca del mercado de electricidad y las caracteristicas meteorologicas de España respectivamente.
Esto se realiza debido a que un gran porcentaje de la electricidad en España son de fuentes renovables, especificamente la energia eolica contempla el 21.6% de la electricidad y la fotovoltaica el 18.4%. Ademas, estas son las principales fuentes que presentan fluctuacion en su produccion, por lo que estas provocarian cambios en el precio de la electricidad durante el dia
De este analisis se concluyo que existen columnas sin ningun dato a traves de todas las filas, por lo que estas se eliminaron. Posterior a esto se realizo un analisis estadistico de los valores de las bases de datos, especificamente analisis de skewwness, maximo, duplicados y correlaciones dentro de los dataframes


Alejandro Sepulveda - Ignacio Quintana