# Validación de la entrega de la persona 1

Fecha: 6 de diciembre de 2026.

## Entorno y comandos

- MiniZinc 2.11.0, compilación 44217507450.
- HiGHS 1.16.0, incluido en el paquete oficial de MiniZinc.
- Python con biblioteca estándar para las pruebas.

```text
minizinc --solver highs --json-stream Proyecto.mzn DatosProyecto/ejemplo_enunciado.dzn
python -m unittest discover -s tests -v
```

Resultado de la última ejecución de pruebas: cinco grupos, sin errores ni fallos, en 24.492 segundos. El tiempo depende del equipo y no constituye un estudio de rendimiento.

## Comprobaciones realizadas

| Comprobación | Cantidad | Resultado |
| --- | --- | --- |
| Casos límite y reglas específicas | 11 instancias | Objetivo igual a la enumeración exhaustiva exacta; salida factible. |
| Casos pequeños generados con semilla 2026 | 12 instancias | Objetivo igual a la enumeración exhaustiva exacta; salida factible. |
| Ejemplo de la sección 2.4 | 1 instancia | Objetivo 0.5, igual a la demostración matemática del informe. |
| Entradas inválidas | 11 entradas | Rechazadas con retorno de error. |
| Soluciones inválidas para el verificador | 5 matrices | Rechazadas: disponibilidad, negativos, recursos, tipo o dimensiones. |

En las 24 instancias válidas se comprobaron las sumas por origen y por destino, la integralidad, el costo, los movimientos y la polarización. Se verificó además que el índice devuelto correspondiera a una mediana ponderada y que el solver informara OPTIMAL_SOLUTION.

El verificador calcula la mediana convencional ordenando las opiniones individuales y promediando los dos valores centrales en población par. Esta comprobación es independiente de las variables binarias y de la linealización del modelo. Los costos y las distancias se recalculan con Fraction a partir de los datos decimales. La enumeración recorre todas las matrices con sumas por origen correctas para los casos pequeños, descarta las que exceden recursos y toma el mejor objetivo restante.

Se incluyeron población de una persona, una única opinión, población par e impar, valores desordenados y repetidos, presupuesto cero, movimientos restrictivos, costos gratuitos, destinos inicialmente vacíos con recargo, costos fraccionarios y presupuestos a ambos lados de un umbral de factibilidad. Se rechazaron poblaciones inconsistentes, n o m nulos, poblaciones negativas, valores fuera de [0,1], costos negativos, diagonal de costos distinta de cero, presupuesto negativo, maxM nulo y dimensiones incompatibles.

Las tres salidas A, B y C incluidas en el informe también se recalcularon exactamente: polarizaciones 4, 3 y 0.5; costos 0, 4.8 y 19.2; movimientos 0, 4 y 14.

## Resultado del ejemplo suministrado

El archivo `.dzn` publicado se ejecutó directamente con HiGHS. La solución obtenida es la guardada en `DatosProyecto/ejemplo_enunciado.resultado.json`: población final `[18,2,0,0,0]`, polarización 0.5, costo 19.2 y 14 movimientos. El estado final observado fue OPTIMAL_SOLUTION. El informe presenta además una prueba independiente de que ninguna solución con polarización menor que 0.5 respeta el presupuesto.

## Revisión del documento y del código

Se revisó la correspondencia entre las restricciones R1-R12, los dominios y la función objetivo del informe y `Proyecto.mzn`. El modelo y las herramientas no contienen comentarios. El PDF se generó desde el archivo editable, se renderizaron sus cinco páginas y se verificaron tablas, fórmulas, símbolos y numeración. Se comprobó también la extracción de los símbolos matemáticos.

## Límites de esta validación

Esta es la verificación de la formulación y de su implementación de referencia. No reemplaza las pruebas sobre las instancias del campus, que no estaban disponibles en la carpeta, ni las cinco instancias de reto, el análisis de árboles, el estudio experimental completo o la validación de la GUI. Tampoco demuestra ausencia de cualquier error para todas las magnitudes posibles: el solver opera con tolerancias y tipos de máquina. La cobertura del criterio de formulación se documenta en las secciones 2.1 a 2.11; la calificación corresponde al docente.
