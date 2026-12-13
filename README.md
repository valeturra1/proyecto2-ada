# MinPol

`Proyecto.mzn` distribuye una población entre opiniones para minimizar la suma de distancias absolutas a la mediana final, con límites de presupuesto y movimientos ponderados.

## Requisitos

MiniZinc con HiGHS como solver principal. Las pruebas usaron MiniZinc 2.11.0 y HiGHS 1.16.0. Gecode 6.6.0 también resolvió el modelo y permitió visualizar el árbol de búsqueda del ejemplo del enunciado mediante CP-Profiler en MiniZinc IDE.

## Ejecución

### Interfaz gráfica

Con Python 3.10 o posterior, Tkinter y MiniZinc con HiGHS, ejecuta desde la raíz del repositorio:

```sh
python -m ProyectoGUIFuentes.interfaz
```

La ventana abre el ejemplo del enunciado. Puedes editar todos sus campos o usar **Abrir archivo…** para cargar una instancia `.mpl` o `.dzn`. **Resolver** valida la entrada, genera `DatosProyecto/DatosProyecto.dzn`, ejecuta `Proyecto.mzn` y muestra la distribución, los traslados y las restricciones verificadas. Consulta [Readme.txt](Readme.txt) para instalar los requisitos y usar una ruta personalizada de MiniZinc.

### Línea de comandos

Desde la raíz del repositorio:

```sh
minizinc --solver highs Proyecto.mzn DatosProyecto/ejemplo_enunciado.dzn
```

En Windows, si MiniZinc no está en el `PATH`:

```powershell
& 'C:\Program Files\MiniZinc\minizinc.exe' --solver highs Proyecto.mzn DatosProyecto/ejemplo_enunciado.dzn
```

Agrega `--statistics` para obtener estadísticas de compilación y resolución. Usa `--time-limit 60000` para limitar a 60 segundos el tiempo de compilación y resolución. El valor se expresa en milisegundos.

## Formato de entrada

El archivo `.dzn` proporciona los datos a MiniZinc. El archivo `.mpl` del ejemplo conserva esos mismos datos en el formato de entrada definido por el profesor.

| Parámetro | Dominio y significado |
|---|---|
| `n` | Entero positivo. Tamaño de la población. |
| `m` | Entero positivo. Número de opiniones, indexadas de `1` a `m`. |
| `p` | Arreglo de `m` enteros entre `0` y `n`. Población inicial por opinión, con suma `n`. |
| `v` | Arreglo de `m` reales en `[0,1]`. Valores de opinión, que pueden repetirse o estar desordenados. |
| `ce` | Arreglo de `m` reales no negativos. Cargo adicional por persona si el destino estaba inicialmente vacío, es decir, si `p[j] = 0`. |
| `c` | Matriz `m × m` de reales no negativos, con diagonal cero y posible asimetría. El costo base por persona de `i` a `j` se multiplica por `1 + p[i]/n`. |
| `ct` | Real no negativo. Presupuesto máximo en unidades originales. |
| `maxM` | Entero positivo. Límite de movimientos ponderados por la distancia entre índices. |

## Formato de salida

El modelo emite un objeto JSON por solución. La salida normal de MiniZinc puede incluir además estadísticas y marcadores de estado.

| Campo | Tipo y significado |
|---|---|
| `x` | Arreglo aplanado de `m × m` enteros en orden por filas. Las filas son orígenes y las columnas, destinos. Con índices de matriz desde 1, `x[i,j]` ocupa la posición `(i-1)*m+j`, también contada desde 1. La diagonal cuenta a quienes conservan su opinión. |
| `poblacion_final` | Arreglo de enteros con la población final por opinión, en orden de índice. |
| `opinion_mediana` | Índice entero de la opinión mediana elegida por el modelo. |
| `polarizacion` | Suma real de las distancias absolutas a la mediana, ponderadas por la población final. |
| `costo` | Costo total real en las unidades originales del presupuesto. |
| `movimientos` | Entero que suma `abs(j-i)` por cada persona asignada de `i` a `j`. |
| `valor_mediana_elegida` | Real igual a `v[opinion_mediana]`. |
| `mediana_convencional` | Real igual al valor central para una población impar o al promedio de los dos valores centrales para una población par, en orden por valor de opinión. Puede diferir de la mediana elegida y producir la misma polarización. |
| `personas_trasladadas` | Entero que cuenta las personas fuera de la diagonal. Cada persona trasladada cuenta una vez, cualquiera que sea su destino. |

Salida obtenida con el ejemplo del enunciado:

```json
{"x":[12, 0, 0, 0, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 2, 0, 0, 0, 0, 0, 0, 0, 0],"poblacion_final":[18, 2, 0, 0, 0],"opinion_mediana":1,"polarizacion":0.5,"costo":19.2,"movimientos":14,"valor_mediana_elegida":0.0,"mediana_convencional":0.0,"personas_trasladadas":8}
```

## Estados de resolución

Interpreta la última solución JSON y el estado final por separado. El separador `----------` indica que se emitió una solución. El código de salida cero por sí solo no demuestra optimalidad.

| Estado | Evidencia en la salida |
|---|---|
| Óptima demostrada | Para este problema de minimización, `==========` confirma la optimalidad de la última solución. Con `--json-stream`, el estado es `OPTIMAL_SOLUTION`. |
| Factible sin optimalidad demostrada | Se emitió una solución y falta una confirmación final de optimalidad. |
| Insatisfacible | `=====UNSATISFIABLE=====` o estado `UNSATISFIABLE`. |
| Desconocido | `=====UNKNOWN=====` o estado `UNKNOWN`. El estado por sí solo no determina la causa. |
| Error | `=====ERROR=====`, estado `ERROR` o un fallo de compilación o ejecución informado por el proceso. Conserva el diagnóstico y revisa `stderr` y el código de salida. |
| Límite de tiempo | Regístralo como causa solo si el solver o el proceso que lo supervisa lo confirma. Con una solución previa, conserva esa solución como factible si falta prueba de optimalidad. Un estado desconocido por sí solo no acredita que se agotó el tiempo. |

Con `--json-stream`, el objeto de solución del modelo se entrega dentro del mensaje de tipo `solution`. Los mensajes de tipo `status` se procesan por separado. [Formato JSON de MiniZinc](https://docs.minizinc.org/en/2.11.0/json-stream.html) · [Marcadores de salida](https://docs.minizinc.org/en/2.11.0/fzn-spec.html#output)

## Precisión numérica

Los cálculos con reales pueden mostrar pequeñas diferencias de punto flotante. Conserva la salida original del solver. Para comparar resultados en instancias pequeñas, usa como punto de partida una tolerancia absoluta de `10^-6`, pendiente de coordinación con Samuel. Es un criterio de comparación que puede requerir ajustes según la escala de los datos. Las restricciones y los valores usados por el solver se mantienen intactos.

## Visualización de árboles

HiGHS no ofrece integración directa con CP-Profiler en la instalación verificada. Gecode 6.6.0 resolvió el modelo y permitió visualizar el árbol de búsqueda del ejemplo del enunciado mediante la opción Profile search de MiniZinc IDE. Para realizar el perfilado, abre Proyecto.mzn junto con el archivo .dzn correspondiente, selecciona Gecode y utiliza Profile search en el menú de ejecución. El árbol obtenido representa la búsqueda de Gecode mediante programación por restricciones y no las relajaciones lineales de HiGHS. HiGHS utiliza su propio procedimiento de optimización entera mixta, basado en Branch and Cut. [Manual de CP-Profiler](https://docs.minizinc.org/en/2.11.0/cpprofiler.html)
