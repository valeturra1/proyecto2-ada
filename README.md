# Proyecto II - MinPol

Entrega de la persona 1: introducción y modelo matemático. Incluye una implementación de referencia en MiniZinc para comprobar la formulación.

## Archivos

- `Informe/persona1.md`: fuente editable de las secciones 1 y 2, con parámetros, variables, restricciones, objetivo, prueba de equivalencia y ejemplo resuelto.
- `output/pdf/Informe_Persona1.pdf`: esas secciones en PDF, listas para integrar al informe grupal.
- `Proyecto.mzn`: formulación genérica lineal entera mixta.
- `DatosProyecto/ejemplo_enunciado.mpl`: entrada original del ejemplo de la sección 2.4.
- `DatosProyecto/ejemplo_enunciado.dzn`: la misma entrada preparada para MiniZinc.
- `tests/test_modelo.py`: verificación independiente con aritmética racional y enumeración de casos pequeños.
- `Informe/validacion.md`: resultados y alcance de la comprobación.
- `herramientas/generar_pdf.py`: generación del PDF desde el documento editable.

## Ejecución

Instalar el paquete oficial de MiniZinc que incluya HiGHS y agregar su ejecutable al PATH. La verificación se realizó con MiniZinc 2.11.0 y HiGHS 1.16.0.

```text
minizinc --solver highs Proyecto.mzn DatosProyecto/ejemplo_enunciado.dzn
```

El ejemplo tiene polarización óptima 0.5. Una solución obtenida tiene población final `[18,2,0,0,0]`, costo 19.2 y 14 movimientos. Pueden existir varias soluciones óptimas; no se debe exigir igualdad de matrices si el valor objetivo y las restricciones son correctos.

## Contrato para los otros integrantes

Los parámetros `.dzn` son `n`, `m`, `p`, `v`, `ce`, `c`, `ct` y `maxM`. Sus tipos y reglas están en el informe. No se ordena `v` ni se renumeran opiniones. `maxM` es un entero positivo. Se rechaza `n=0`, porque el costo y la mediana no están definidos para población vacía.

La salida de cada solución es un objeto JSON con `x`, `poblacion_final`, `opinion_mediana`, `polarizacion`, `costo` y `movimientos`. `x` contiene m*m enteros por filas: su posición `(i-1)*m+(j-1)` corresponde a x[i,j], para índices matemáticos desde 1. La diagonal representa personas que permanecen. `opinion_mediana` es un índice desde 1 y puede representar un extremo del intervalo de medianas si n es par.

Para integrar la GUI se recomienda ejecutar con `--json-stream`. MiniZinc emite eventos por línea; el JSON de la solución está en `output.default` del evento `solution`. El evento `status` informa si hay `OPTIMAL_SOLUTION`. No se debe presentar como óptima una solución cuando solo se recibió un evento `solution`. El proceso puede terminar sin solución, con error o sin haber demostrado optimalidad. La GUI debe manejar esos estados. El botón y la conversión automática de `.mpl` a `.dzn` corresponden a la persona 4 y no están implementados aquí.

## Pruebas

Se necesita Python 3.10 o posterior. Las pruebas utilizan únicamente su biblioteca estándar y el ejecutable de MiniZinc con HiGHS.

```text
python -m unittest discover -s tests -v
```

Si MiniZinc no está en PATH, definir `MINIZINC` con la ruta del ejecutable. En PowerShell:

```powershell
$env:MINIZINC = 'C:/ruta/a/minizinc.exe'
python -m unittest discover -s tests -v
```

Las fracciones exactas se usan solo en la comprobación independiente de casos pequeños. El modelo MiniZinc utiliza reales de máquina y tolerancias del solver; no se garantiza precisión ilimitada para datos arbitrariamente grandes o decimales con precisión arbitraria.

## Regenerar el PDF

La generación del documento requiere ReportLab y las fuentes Arial del sistema. No son dependencias del modelo ni de las pruebas.

```text
python -m pip install reportlab
python herramientas/generar_pdf.py
```

En un sistema sin Arial, se pueden indicar rutas a fuentes TrueType equivalentes mediante `--fuente` y `--negrita`.

## Alcance pendiente del equipo

El PDF incluido contiene únicamente las secciones de la persona 1. No se denomina `Informe.pdf` para evitar confundirlo con la entrega grupal completa. Deben añadirse las secciones 3 a 8: implementación y Branch and Bound, pruebas y análisis completos, interfaz, enlace al video y conclusiones. También faltan las cinco instancias propias de `MisInstancias`, los datos del campus, las fuentes de `ProyectoGUIFuentes`, el video y la preparación de la sustentación. No se crean carpetas vacías ni resultados ficticios para representar estos pendientes.

La entrega final debe incorporar `Readme.txt`, `Informe.pdf`, `Proyecto.mzn`, `DatosProyecto`, `ProyectoGUIFuentes` y `MisInstancias`, y respetar el nombre del ZIP exigido por el enunciado. La fecha límite indicada allí es el 15 de diciembre de 2026 a las 23:59.

## Fuente de MiniZinc

- Descarga oficial: https://www.minizinc.org/downloads/
- Documentación de solvers: https://docs.minizinc.dev/en/stable/solvers.html
