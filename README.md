# MinPol

Modelo de optimización para minimizar la polarización de una población, sujeto a un presupuesto y a un límite de movimientos. Está implementado en MiniZinc mediante programación lineal entera mixta.

## Requisitos

- MiniZinc con el solver HiGHS incluido.
- El ejecutable `minizinc` disponible en el PATH.

El modelo se verificó con MiniZinc 2.11.0 y HiGHS 1.16.0.

## Archivos

- `Proyecto.mzn`: modelo de optimización.
- `DatosProyecto/ejemplo_enunciado.mpl`: datos del ejemplo en el formato del enunciado.
- `DatosProyecto/ejemplo_enunciado.dzn`: datos preparados para ejecutar en MiniZinc.
- `DatosProyecto/ejemplo_enunciado.resultado.json`: resultado obtenido para el ejemplo.
- `Informe/modelo_matematico.md`: descripción y justificación del modelo matemático.
- `output/pdf/Modelo_Matematico.pdf`: documento del modelo en PDF.

## Ejecución

Desde la carpeta del proyecto:

```text
minizinc --solver highs Proyecto.mzn DatosProyecto/ejemplo_enunciado.dzn
```

También se puede abrir `Proyecto.mzn` en MiniZinc IDE, seleccionar HiGHS y ejecutar con el archivo de datos `.dzn`.

El archivo `.mpl` conserva la entrada original como referencia. El modelo se ejecuta con `.dzn`; no incluye conversión automática entre ambos formatos.

## Datos de entrada

| Parámetro | Descripción |
| --- | --- |
| `n` | Número de personas, mayor que cero. |
| `m` | Número de opiniones, mayor que cero. |
| `p` | Población inicial de cada opinión; su suma debe ser `n`. |
| `v` | Valores de las opiniones en el intervalo [0,1]. |
| `ce` | Recargos por llegar a opiniones inicialmente vacías. |
| `c` | Matriz de costos base; su diagonal debe ser cero. |
| `ct` | Presupuesto máximo, no negativo. |
| `maxM` | Máximo de movimientos, entero positivo. |

Los costos y recargos deben ser no negativos. Los índices de las opiniones se conservan: trasladar una persona de `i` a `j` consume `abs(j-i)` movimientos.

## Resultados

Cada solución se muestra como un objeto JSON con la matriz `x` aplanada por filas, la población final, el índice de una mediana, la polarización, el costo y los movimientos usados. La diagonal de `x` indica las personas que permanecen en su opinión.

Para el ejemplo incluido, la polarización óptima es **0.5**. Una solución tiene población final `[18,2,0,0,0]`, costo **19.2** y **14 movimientos**. Pueden existir varias matrices con el mismo valor óptimo.

Para obtener eventos JSON de MiniZinc:

```text
minizinc --solver highs --json-stream Proyecto.mzn DatosProyecto/ejemplo_enunciado.dzn
```

El estado `OPTIMAL_SOLUTION` confirma que el solver demostró optimalidad. Una solución factible obtenida antes de terminar la búsqueda no garantiza ese estado. Los cálculos con números reales están sujetos a las tolerancias numéricas del solver.

## Documentación

- [Descarga de MiniZinc](https://www.minizinc.org/downloads/)
- [Documentación de solvers](https://docs.minizinc.dev/en/stable/solvers.html)
