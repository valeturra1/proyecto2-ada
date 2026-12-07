# MinPol

Modelo en MiniZinc para minimizar la polarización de una población con límites de presupuesto y movimientos.

## Requisitos

MiniZinc con el solver HiGHS.

## Ejecución

```text
minizinc --solver highs Proyecto.mzn DatosProyecto/ejemplo_enunciado.dzn
```

`Proyecto.mzn` contiene el modelo. El archivo `.dzn` contiene los datos para MiniZinc y el `.mpl` conserva esos datos en el formato de entrada del enunciado.
