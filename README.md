# MinPol

`Proyecto.mzn` distribuye una población entre opiniones para minimizar la polarización, respetando un presupuesto y un límite de movimientos.

## Informe

El [informe del proyecto](Informe.pdf) está en la raíz del repositorio. Incluye el modelo formal y su justificación, los detalles de implementación, el análisis de Branch and Bound, las pruebas y sus resultados, la interfaz gráfica y las conclusiones. En la sección 7 están los enlaces al video y al código fuente.

## Requisitos

- Python 3.10 o posterior con Tkinter.
- MiniZinc con el solver HiGHS. El instalador oficial de MiniZinc para Windows incluye HiGHS: https://www.minizinc.org/downloads/
- No se necesitan paquetes adicionales de Python para abrir la interfaz.

En Linux, si Tkinter no está instalado, se puede instalar con `python3-tk` en sistemas basados en Debian.

## Carpetas y archivos principales

- `Informe.pdf`: informe del proyecto con el modelo, los análisis, los resultados y el enlace al video.
- `Proyecto.mzn`: modelo de optimización que resuelve el problema.
- `ProyectoGUIFuentes/interfaz.py`: ventana principal de la aplicación.
- `ProyectoGUIFuentes/datos.py`: lectura, validación y conversión de entradas `.mpl` y `.dzn`; ejecución de MiniZinc.
- `ProyectoGUIFuentes/resultados.py`: visualización de la distribución, los traslados y las restricciones.
- `DatosProyecto/`: ejemplo del enunciado, las 31 instancias del banco del profesor en `pruebas_dzn/dzn/` y el archivo `.dzn` generado por la interfaz.
- `MisInstancias/`: cinco instancias diseñadas por el equipo, en formato `.mpl` y `.dzn`, y sus resultados esperados.
- `Pruebas/ejecutar.py`: ejecuta la batería de pruebas y guarda sus resultados.
- `Pruebas/verificar.py`: comprueba de forma independiente que una solución respete las restricciones.
- `.gitignore`: excluye archivos temporales, entre ellos el `.dzn` generado por la interfaz.

## Ejecutar la interfaz gráfica

Abre una terminal en la raíz del repositorio, donde se encuentra `Proyecto.mzn`, y ejecuta:

```powershell
python -m ProyectoGUIFuentes.interfaz
```

En Windows también puedes usar `py` en lugar de `python` si ese es el comando configurado en tu equipo.

La ventana abre el ejemplo del enunciado. Puedes editar todos sus campos o usar **Abrir archivo…** para cargar una instancia `.mpl` o `.dzn`. También puedes configurar los datos directamente en el formulario. Separa los valores con comas y escribe los decimales con punto. En la matriz de costos, cada fila corresponde a un origen y cada columna a un destino.

Al pulsar **Resolver**, la aplicación valida la entrada actual, genera o sobrescribe `DatosProyecto/DatosProyecto.dzn` y ejecuta `Proyecto.mzn` con HiGHS. MiniZinc recibe un límite de 60 segundos. La solución se muestra en la ventana. El `.dzn` generado contiene los datos de entrada, no la solución.

- **Distribución** compara las poblaciones inicial y final por opinión.
- **Traslados** muestra el origen, el destino, las personas trasladadas, los movimientos ponderados y el costo.
- **Restricciones** muestra la conservación de la población, la disponibilidad por origen, el presupuesto y el límite de movimientos.

La interfaz muestra la polarización inicial y final, el costo frente al presupuesto y los movimientos frente al límite. También indica si MiniZinc demostró la optimalidad o si se obtuvo una solución factible sin demostrar optimalidad.

Si MiniZinc está instalado en una ruta personalizada, indícala así en Windows:

```powershell
python -m ProyectoGUIFuentes.interfaz --minizinc "C:\ruta\a\minizinc.exe"
```

## Ejecutar el modelo por terminal

Desde la raíz del repositorio, este comando ejecuta el modelo con el ejemplo, sin abrir la interfaz:

```powershell
minizinc --solver highs Proyecto.mzn DatosProyecto/ejemplo_enunciado.dzn
```

Si MiniZinc no está en el `PATH`, indica la ruta al ejecutable:

```powershell
& "C:\Program Files\MiniZinc\minizinc.exe" --solver highs Proyecto.mzn DatosProyecto/ejemplo_enunciado.dzn
```

Agrega `--statistics` para mostrar estadísticas de compilación y resolución. Puedes limitar la ejecución a 60 segundos con `--time-limit 60000`. El valor se expresa en milisegundos.

## Ejecutar pruebas sin la interfaz

`Pruebas/ejecutar.py` ejecuta las cinco instancias del equipo, el ejemplo del enunciado y las instancias del banco oficial que se incluyan en un archivo ZIP. Para cada instancia, calcula una referencia independiente cuando el tamaño lo permite, ejecuta MiniZinc y verifica las soluciones.

El banco incluido con el proyecto está en `DatosProyecto/pruebas_dzn/dzn/`. Para preparar el ZIP en Windows, abre PowerShell en la raíz del repositorio y ejecuta:

```powershell
$carpetaTemporal = Join-Path $env:TEMP "minpol-pruebas"
New-Item -ItemType Directory -Force -Path (Join-Path $carpetaTemporal "dzn") | Out-Null
Copy-Item ".\DatosProyecto\pruebas_dzn\dzn\*.dzn" (Join-Path $carpetaTemporal "dzn")
Compress-Archive -Path (Join-Path $carpetaTemporal "dzn") -DestinationPath "..\pruebas_dzn.zip" -Force
```

El ZIP debe contener los archivos con rutas como `dzn/MinPol1.dzn`. Después ejecuta la batería desde la raíz del repositorio:

```powershell
python Pruebas/ejecutar.py --zip "..\pruebas_dzn.zip"
```

Si MiniZinc no está en el `PATH`, puedes indicar su ruta:

```powershell
python Pruebas/ejecutar.py --zip "..\pruebas_dzn.zip" --minizinc "C:\Program Files\MiniZinc\minizinc.exe"
```

El ejecutor usa HiGHS por defecto y aplica un límite de 30 segundos por instancia. Puedes cambiar el límite con `--segundos`, cuyo valor se expresa en segundos. Para cambiar el solver, usa `--solver`.

Los resultados se guardan en `tmp/experimentos/`, con la tabla `resultados.csv`, las gráficas y los registros de MiniZinc. El ejecutor termina con código distinto de cero si encuentra errores.

La opción `--solo-referencia` omite la ejecución de MiniZinc y calcula la referencia independiente cuando el tamaño de la instancia permite enumerarla. Aun con esta opción, el ejecutor requiere el ZIP:

```powershell
python Pruebas/ejecutar.py --zip "..\pruebas_dzn.zip" --solo-referencia
```

## Formato de entrada

El archivo `.mpl` sigue el formato de entrada definido en el enunciado. El `.dzn` contiene los mismos parámetros con la sintaxis que consume MiniZinc.

| Parámetro | Dominio y significado |
|---|---|
| `n` | Entero positivo. Tamaño de la población. |
| `m` | Entero positivo. Número de opiniones, indexadas de `1` a `m`. |
| `p` | Arreglo de `m` enteros entre `0` y `n`. Población inicial por opinión, con suma `n`. |
| `v` | Arreglo de `m` reales en `[0,1]`. Valores de opinión, que pueden repetirse o estar desordenados. |
| `ce` | Arreglo de `m` reales no negativos. Cargo adicional por persona si el destino estaba inicialmente vacío. |
| `c` | Matriz `m × m` de reales no negativos, con diagonal cero y posible asimetría. El costo base por persona de `i` a `j` se multiplica por `1 + p[i]/n`. |
| `ct` | Real no negativo. Presupuesto máximo en unidades originales. |
| `maxM` | Entero positivo. Límite de movimientos ponderados por la distancia entre índices. |

## Formato de salida

El modelo emite un objeto JSON por solución. La salida normal de MiniZinc puede incluir además estadísticas y marcadores de estado.

| Campo | Tipo y significado |
|---|---|
| `x` | Arreglo aplanado de `m × m` enteros en orden por filas. Las filas son orígenes y las columnas, destinos. La diagonal cuenta a quienes conservan su opinión. |
| `poblacion_final` | Arreglo de enteros con la población final por opinión. |
| `opinion_mediana` | Índice de la opinión mediana elegida por el modelo. |
| `polarizacion` | Suma de las distancias absolutas a la mediana, ponderadas por la población final. |
| `costo` | Costo total en las unidades originales del presupuesto. |
| `movimientos` | Suma de `abs(j-i)` por cada persona asignada de `i` a `j`. |
| `valor_mediana_elegida` | Valor de opinión correspondiente a `opinion_mediana`. |
| `mediana_convencional` | Mediana convencional de los valores de opinión en la población final. Puede diferir de la mediana elegida y producir la misma polarización. |
| `personas_trasladadas` | Personas fuera de la diagonal de `x`. Cada persona trasladada cuenta una vez. |

Salida obtenida con el ejemplo del enunciado:

```json
{"x":[12,0,0,0,0,4,0,0,0,0,0,0,0,0,0,2,2,0,0,0,0,0,0,0,0],"poblacion_final":[18,2,0,0,0],"opinion_mediana":1,"polarizacion":0.5,"costo":19.2,"movimientos":14,"valor_mediana_elegida":0.0,"mediana_convencional":0.0,"personas_trasladadas":8}
```

## Estados de resolución

Interpreta la última solución JSON y el estado final por separado. El separador `----------` indica que se emitió una solución. Un código de salida cero, por sí solo, no demuestra optimalidad.

| Estado | Significado |
|---|---|
| `OPTIMAL_SOLUTION` | MiniZinc confirmó la optimalidad de la solución. |
| `UNKNOWN` | No se determinó el resultado. Este estado por sí solo no indica la causa. |
| `UNSATISFIABLE` | No existe una solución que cumpla las restricciones. |
| `UNBOUNDED` o `UNSAT_OR_UNBOUNDED` | El solver reportó falta de cota o no pudo distinguir entre falta de cota e insatisfacibilidad. |
| `ERROR` | Hubo un error de compilación o ejecución. Revisa el diagnóstico y el código de salida. |

Si se agota el tiempo y ya se había emitido una solución, esta puede ser factible aunque no se haya demostrado su optimalidad. El estado `UNKNOWN` por sí solo no confirma que se agotó el tiempo.

Con `--json-stream`, MiniZinc entrega las soluciones y el estado en mensajes JSON separados. Consulta el [formato JSON de MiniZinc](https://docs.minizinc.org/en/2.11.0/json-stream.html) y los [marcadores de salida](https://docs.minizinc.org/en/2.11.0/fzn-spec.html#output).

## Precisión numérica

Los cálculos con reales pueden presentar pequeñas diferencias de punto flotante. El verificador usa una tolerancia absoluta de `10^-6` para comparar valores reales. Los datos de entrada y los valores usados por el modelo no se modifican.

## Visualización de árboles de búsqueda

HiGHS no ofrece integración directa con CP-Profiler en la instalación verificada. Para visualizar un árbol de búsqueda, abre `Proyecto.mzn` junto con el `.dzn` correspondiente en MiniZinc IDE, selecciona Gecode y activa **Profile search**. El árbol representa la búsqueda de Gecode, no las relajaciones lineales de HiGHS. HiGHS resuelve el modelo de optimización entera mixta con su propio procedimiento de búsqueda. Consulta el [manual de CP-Profiler](https://docs.minizinc.org/en/2.11.0/cpprofiler.html).
