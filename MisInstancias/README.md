# Cinco instancias de reto MinPol

Cada instancia de reto tiene un archivo `.mpl` en el formato del enunciado y un `.dzn` equivalente para ejecutar el modelo. `esperados.json` incluye un traslado testigo y la polarización óptima de cada caso. La matriz `x` está aplanada por filas, con orígenes en las filas y destinos en las columnas. Se aceptan otras matrices factibles con el mismo objetivo.

| Instancia | Qué comprueba | Polarización inicial | Óptimo |
|---|---|---:|---:|
| 01 – Presupuesto cero | Cualquier cambio cuesta y dejar la distribución inicial es la única opción. | 2 | 2 |
| 02 – Movimientos ponderados | Un salto de 3 a 1 consume dos movimientos. También se pueden hacer dos saltos contiguos, cada uno de medio punto de opinión. | 2 | 1 |
| 03 – Destino vacío | El presupuesto permite pagar el cargo de 2 para que una persona ocupe la opinión intermedia. El costo ponderado impide un salto directo entre extremos. | 1 | 0,5 |
| 04 – Mediana desordenada | Valores repetidos e índices desordenados. Los dos valores centrales son 0 y 0,75, y la mediana convencional es 0,375. | 2,5 | 2,5 |
| 05 – Costo asimétrico a mayor escala | Con 60 personas y 4 opiniones, trasladar las 24 personas de la opinión 2 a la 1 agota exactamente el presupuesto de 33,6 y el límite de 24 movimientos. La dirección contraria cuesta 4,8 por persona. | 24 | 0 |
