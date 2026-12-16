MINPOL | PROYECTO DE ANÁLISIS DE ALGORITMOS II

CONTENIDO DE LA ENTREGA

- Informe.pdf: informe del proyecto con el modelo formal y su justificación,
  los detalles de implementación, el análisis de Branch and Bound, las pruebas,
  el análisis de resultados, la interfaz gráfica y las conclusiones. La sección
  7 incluye los enlaces al video y al código fuente.
- Proyecto.mzn: modelo de optimización de la polarización.
- ProyectoGUIFuentes/interfaz.py: ventana principal y controles de la aplicación.
- ProyectoGUIFuentes/datos.py: lectura y validación de instancias .mpl y .dzn,
  generación de datos .dzn y ejecución de MiniZinc.
- ProyectoGUIFuentes/resultados.py: visualización de la solución y las
  restricciones.
- DatosProyecto/ejemplo_enunciado.mpl: ejemplo de entrada en el formato del
  enunciado.
- DatosProyecto/ejemplo_enunciado.dzn: el mismo ejemplo en formato MiniZinc.
- DatosProyecto/pruebas_dzn/dzn/: las 31 instancias del banco del profesor.
- DatosProyecto/DatosProyecto.dzn: archivo de datos generado o actualizado
  por la interfaz cuando se pulsa Resolver.
- MisInstancias/01_presupuesto_cero.mpl y .dzn: caso con presupuesto cero.
- MisInstancias/02_movimientos_ponderados.mpl y .dzn: caso sobre movimientos
  ponderados.
- MisInstancias/03_destino_vacio.mpl y .dzn: caso con un destino inicialmente
  vacío y su costo adicional.
- MisInstancias/04_mediana_desordenada.mpl y .dzn: caso con opiniones
  repetidas y valores desordenados.
- MisInstancias/05_costo_asimetrico.mpl y .dzn: caso de mayor tamaño con
  costos asimétricos.
- MisInstancias/esperados.json: soluciones testigo y resultados esperados de
  las cinco instancias del equipo.
- MisInstancias/README.md: descripción de las cinco instancias.
- Pruebas/verificar.py: verificador independiente de soluciones y datos.
- Pruebas/ejecutar.py: ejecutor de pruebas por terminal con MiniZinc y con
  enumeración independiente cuando el tamaño permite calcularla.
- README.md: documentación de entrada, salida, modelo, interfaz y ejecución
  de la batería de pruebas.
- .gitignore: exclusión de archivos locales y temporales.

REQUISITOS

- Python 3.10 o posterior.
- Tkinter, incluido normalmente con Python para Windows.
- MiniZinc con el solver HiGHS. El instalador oficial incluye HiGHS:
  https://www.minizinc.org/downloads/
- La interfaz y los scripts no necesitan paquetes adicionales de Python.

Para revisar que Tkinter esté disponible, ejecuta «python -m tkinter» en una
terminal. En Linux basado en Debian, instala el paquete «python3-tk» si hace
falta.

EJECUTAR LA INTERFAZ

1. Instala Python y MiniZinc con HiGHS.
2. Abre PowerShell en la carpeta del repositorio, donde está Proyecto.mzn.
3. Ejecuta:

   python -m ProyectoGUIFuentes.interfaz

   Si Windows reconoce «py» pero no «python», puedes usar:

   py -m ProyectoGUIFuentes.interfaz

4. La ventana carga el ejemplo del enunciado. Puedes cambiar los datos,
   seleccionar «Abrir archivo…» para cargar un .mpl o .dzn, o editar los
   campos directamente. Escribe los decimales con punto. En la matriz de
   costos, cada fila es un origen y cada columna un destino.
5. Pulsa «Resolver». La aplicación valida los datos, guarda la entrada actual
   en DatosProyecto/DatosProyecto.dzn y ejecuta Proyecto.mzn con HiGHS. MiniZinc
   tiene un límite de 60 segundos por ejecución.
6. Consulta las pestañas «Distribución», «Traslados» y «Restricciones» para
   revisar la población inicial y final, las personas trasladadas, los costos,
   los movimientos ponderados y el cumplimiento de las restricciones.

Si MiniZinc está instalado en una ruta personalizada, indícala al iniciar la
aplicación. Sustituye la ruta del ejemplo por la ubicación de minizinc.exe:

   python -m ProyectoGUIFuentes.interfaz --minizinc "C:\ruta\a\minizinc.exe"

La interfaz muestra la solución y el estado de MiniZinc. El archivo
DatosProyecto/DatosProyecto.dzn contiene la entrada utilizada, no la solución.
Cada ejecución válida actualiza ese mismo archivo.

EJECUTAR EL MODELO POR TERMINAL

Desde la raíz del repositorio, ejecuta el modelo con el ejemplo:

   minizinc --solver highs Proyecto.mzn DatosProyecto/ejemplo_enunciado.dzn

En Windows también puedes indicar la ruta completa del ejecutable:

   & "C:\Program Files\MiniZinc\minizinc.exe" --solver highs Proyecto.mzn DatosProyecto/ejemplo_enunciado.dzn

EJECUTAR PRUEBAS SIN LA INTERFAZ

Pruebas/ejecutar.py corre las cinco instancias propias, el ejemplo del
enunciado y los archivos .dzn de un banco oficial proporcionado aparte en un
ZIP. El ZIP debe contener las entradas con rutas como dzn/MinPol1.dzn.

Desde PowerShell, en la raíz del repositorio, prepara el ZIP a partir de la
carpeta DatosProyecto/pruebas_dzn/dzn que acompaña el proyecto:

   $carpetaTemporal = Join-Path $env:TEMP "minpol-pruebas"
   New-Item -ItemType Directory -Force -Path (Join-Path $carpetaTemporal "dzn") | Out-Null
   Copy-Item ".\DatosProyecto\pruebas_dzn\dzn\*.dzn" (Join-Path $carpetaTemporal "dzn")
   Compress-Archive -Path (Join-Path $carpetaTemporal "dzn") -DestinationPath "..\pruebas_dzn.zip" -Force

Luego ejecuta la batería automática:

   python Pruebas/ejecutar.py --zip "..\pruebas_dzn.zip"

Si MiniZinc no está en el PATH, indica su ubicación:

   python Pruebas/ejecutar.py --zip "..\pruebas_dzn.zip" --minizinc "C:\Program Files\MiniZinc\minizinc.exe"

MiniZinc usa HiGHS por defecto y dispone de 30 segundos por instancia. El
límite se puede cambiar con «--segundos». Los resultados, registros y gráficas
se guardan en tmp/experimentos/.

La opción «--solo-referencia» ejecuta la enumeración independiente y omite
MiniZinc. También requiere el ZIP del banco:

   python Pruebas/ejecutar.py --zip "..\pruebas_dzn.zip" --solo-referencia

Los archivos .mpl y .dzn incluidos con las cinco instancias propias se pueden
cargar desde la interfaz individualmente. La batería de Pruebas/ejecutar.py
procesa las instancias del ZIP además de las instancias propias y el ejemplo.
