# MinPol: introducción y modelo matemático

Proyecto II - Análisis de Algoritmos II - 2026-II

## 1. Introducción y descripción del problema

La polarización de una población se mide en este proyecto mediante el esfuerzo necesario para acercar sus opiniones a un consenso. Una población puede compartir una opinión extrema y, aun así, tener polarización cero si todas las personas piensan igual. Por eso el objetivo de MinPol es reducir la dispersión de las opiniones y no necesariamente llevarlas al centro del intervalo [0,1].

Se tienen n personas distribuidas entre m opiniones. Cada opinión i tiene un valor real v[i] y una población inicial p[i]. La decisión consiste en determinar cuántas personas de cada opinión inicial terminarán en cada opinión final. Los cambios deben respetar un presupuesto ct y un máximo maxM de movimientos. La solución buscada minimiza la polarización de la distribución resultante.

El costo de trasladar personas depende del origen y del destino, de la proporción inicial de personas en el origen y de un recargo por persona cuando el destino estaba inicialmente vacío. Además, mover una persona desde i hasta j consume |j-i| movimientos. Esta distancia entre índices no se sustituye por la diferencia entre los valores de las opiniones.

La polarización se calcula como la suma de las distancias de todas las personas a la mediana de sus opiniones. Para una distribución final q:

    Pol(q,v) = Σ[j ∈ I] q[j] · |v[j] - mediana(q,v)|

El objetivo de esta formulación es representar exactamente estas reglas mediante programación lineal entera mixta. Se incluyen parámetros, variables, restricciones, función objetivo y una justificación de equivalencia con el problema original. El modelo es genérico: no fija el tamaño de la población, el número de opiniones ni los datos del ejemplo.

## 2. Modelo matemático

### 2.1. Conjuntos y condiciones de entrada

    I = {1,...,m}, con n ≥ 1 y m ≥ 1.

n debe ser positivo porque aparece en el denominador del costo y porque la mediana de una población vacía no está definida. Los números reales de entrada deben ser finitos. No se supone que los valores v estén ordenados ni que sean distintos. Los índices se conservan, pues determinan el costo en movimientos.

### 2.2. Parámetros

| Símbolo | Dominio | Significado |
| --- | --- | --- |
| n | entero positivo | Número total de personas. |
| m | entero positivo | Número de opiniones posibles. |
| p[i] | entero entre 0 y n | Población inicial en la opinión i. La suma de p[i] es n. |
| v[i] | real en [0,1] | Valor de la opinión i. |
| c[i,j] | real no negativo | Costo base individual del cambio de i a j. c[i,i] = 0. |
| ce[j] | real no negativo | Recargo por persona que llega a j si p[j] = 0. |
| ct | real no negativo | Presupuesto máximo de la solución. |
| maxM | entero positivo | Máximo total permitido de movimientos. |

Se aceptan costos nulos, coherentemente con la diagonal exigida y con el significado de un esfuerzo gratuito. El último valor de la entrada .mpl representa maxM; aunque la descripción de esa línea repite «costo», la formalización y el ejemplo lo identifican como el límite de movimientos.

### 2.3. Coeficientes calculados a partir de la entrada

    e[j] = 1 si p[j] = 0; e[j] = 0 en otro caso.
    a[i,j] = c[i,j] · (1 + p[i]/n) + e[j] · ce[j]
    A[i,j] = n · a[i,j] = c[i,j] · (n + p[i]) + n · e[j] · ce[j]
    d[j,k] = |v[j] - v[k]|; h = floor(n/2).
    L[k] = {j ∈ I : v[j] < v[k]}; R[k] = {j ∈ I : v[j] > v[k]}.

Todos estos coeficientes son constantes. En particular, e[j] depende de la población inicial y no cambia cuando otras personas llegan al destino. El recargo se aplica a cada persona trasladada, no una sola vez por destino. Para evitar dividir cada coeficiente por n, la implementación usa A y multiplica el presupuesto por n, sin redondear los datos ni alterar la desigualdad.

### 2.4. Variables de decisión y auxiliares

| Variable | Dominio | Interpretación |
| --- | --- | --- |
| x[i,j] | entero, 0 ≤ x[i,j] ≤ p[i] | Personas inicialmente en i que terminan en j. |
| q[j] | entero, 0 ≤ q[j] ≤ n | Población final en j. |
| z[k] | binaria, z[k] ∈ {0,1} | Vale 1 cuando v[k] se elige como una mediana ponderada. |
| t[j,k] | real, 0 ≤ t[j,k] ≤ n | Representa exactamente q[j] · z[k] mediante restricciones lineales. |

La diagonal x[i,i] representa personas que permanecen en su opinión. No se cobra por permanecer: c[i,i] es cero y, si p[i] es cero, la conservación del origen fuerza toda su fila a cero. Cada persona recibe un único destino desde su origen inicial. La matriz no representa rutas con escalas ni permite reutilizar personas recién llegadas como población de otro origen.

### 2.5. Restricciones de población

    (R1) Σ[j ∈ I] x[i,j] = p[i]                           para todo i ∈ I.
    (R2) q[j] = Σ[i ∈ I] x[i,j]                           para todo j ∈ I.
    (R3) Σ[j ∈ I] q[j] = n.

R1 distribuye exactamente a todas las personas de cada origen y evita trasladar más personas de las disponibles. R2 construye la distribución final. R3 hace explícita la conservación de la población, aunque se deduce de R1, R2 y la condición de entrada Σp[i] = n. La integralidad impide fraccionar personas. Los límites x[i,j] ≤ p[i] también son redundantes con R1 y la no negatividad, pero se incluyen para dejar disponibles cotas directas.

### 2.6. Restricciones de recursos

    (R4) Σ[i,j ∈ I] A[i,j] · x[i,j] ≤ n · ct.
    (R5) Σ[i,j ∈ I] |j-i| · x[i,j] ≤ maxM.

R4 es exactamente la restricción Σa[i,j]x[i,j] ≤ ct multiplicada por n > 0. R5 contabiliza personas por distancia entre índices: mover tres personas de la opinión 1 a la 4 consume nueve movimientos. No se cuenta solamente el número de personas que cambian ni el número de pares origen-destino utilizados.

### 2.7. Selección de una mediana ponderada

    (R6) Σ[k ∈ I] z[k] = 1.
    (R7) Σ[j ∈ L[k]] q[j] ≤ h + n · (1-z[k])              para todo k ∈ I.
    (R8) Σ[j ∈ R[k]] q[j] ≤ h + n · (1-z[k])              para todo k ∈ I.

Si z[k] = 1, a cada lado estricto de v[k] puede haber como máximo floor(n/2) personas. Esta condición caracteriza una mediana de las opiniones de la población final. Si z[k] = 0, el lado derecho es h+n y la restricción queda inactiva, pues ningún subconjunto de la población supera n personas. La cota grande utilizada es n, una constante derivada de la entrada.

Las comparaciones usan valores v, no posiciones del arreglo. Esto permite valores desordenados o repetidos. Con población impar, el valor elegido coincide con el valor central. Con población par, puede elegirse uno de los extremos del intervalo entre los dos valores centrales. Aunque el promedio de esos dos valores pueda ser distinto, la suma de distancias absolutas es constante en todo ese intervalo. Por eso la polarización calculada coincide con la que usa la mediana convencional definida como su promedio.

### 2.8. Linealización exacta y función objetivo

    (R9)  t[j,k] ≤ q[j]                                  para todo j,k ∈ I.
    (R10) t[j,k] ≤ n · z[k]                               para todo j,k ∈ I.
    (R11) t[j,k] ≥ q[j] - n · (1-z[k])                    para todo j,k ∈ I.
    (R12) t[j,k] ≥ 0                                     para todo j,k ∈ I.
    (FO)  minimizar P = Σ[j,k ∈ I] d[j,k] · t[j,k].

Si z[k] = 0, R10 y R12 obligan a t[j,k] = 0. Si z[k] = 1, R9 y R11 obligan a t[j,k] = q[j]. Por tanto, la linealización representa el producto exactamente, aun cuando t sea continua. Como se elige un único k y ese k representa una mediana, la función objetivo es exactamente Pol(q,v). Se puede acotar 0 ≤ P ≤ n porque todos los valores de opinión están en [0,1].

### 2.9. Tipo de modelo y justificación de corrección

Es un modelo de programación lineal entera mixta: x y q son enteras, z es binaria y t es continua. Todas las restricciones y la función objetivo son lineales en las variables. Las divisiones, valores absolutos y comparaciones que aparecen en los coeficientes se calculan únicamente con parámetros. No se multiplica una variable por otra en la implementación.

De una solución factible del problema al modelo: se asigna cada persona a su destino final y se construye x, incluyendo a quienes permanecen en la diagonal. Se define q como la suma por destino. La disponibilidad, presupuesto y movimientos garantizan R1-R5. Toda población no vacía tiene una mediana que puede elegirse entre los valores presentes; se activa su z y se asigna t[j,k] = q[j]z[k]. Así se cumplen R6-R12 y el objetivo coincide con la polarización original.

Del modelo al problema: R1 y la integralidad permiten repartir las personas de cada origen entre destinos sin duplicarlas. R2 obtiene exactamente su población final; R4 y R5 garantizan los recursos disponibles. R6-R8 seleccionan una mediana y R9-R12 calculan sus distancias ponderadas sin aproximar el producto. Toda solución factible del modelo representa una solución válida de MinPol con la misma polarización.

En consecuencia, ninguna solución original se excluye y ninguna solución inválida se incorpora. Como ambas representaciones conservan el valor objetivo, sus óptimos coinciden. Para una entrada válida, conservar a todas las personas en su opinión siempre es factible y tiene costo y movimientos cero. Los dominios son acotados, por lo que existe una solución óptima.

La formulación matemática admite parámetros reales. En un computador se ingresan representaciones decimales finitas y el solver usa tolerancias numéricas: no se debe prometer exactitud aritmética ilimitada para magnitudes arbitrarias. Las pruebas de referencia usan fracciones y recalculan costos y polarización de manera independiente. Una ejecución interrumpida con una solución factible no demuestra optimalidad; debe comprobarse el estado final del solver.

### 2.10. Aplicación al ejemplo de la sección 2.4

Se usan n = 20, m = 5, p = (12,4,0,4,0), v = (0,0.25,0.5,0.75,1), ct = 20 y maxM = 18. Los demás costos son los de las tablas del enunciado. Las tres salidas siguientes respetan las restricciones. Los componentes de x no mencionados son cero.

| Salida | Componentes no nulos de x | q | Costo | Movs. | Pol. |
| --- | --- | --- | --- | --- | --- |
| A | x[1,1]=12; x[2,2]=4; x[4,4]=4 | (12,4,0,4,0) | 0 | 0 | 4 |
| B | x[1,1]=12; x[2,1]=4; x[4,4]=4 | (16,0,0,4,0) | 4.8 | 4 | 3 |
| C | x[1,1]=12; x[2,1]=4; x[4,1]=2; x[4,2]=2 | (18,2,0,0,0) | 19.2 | 14 | 0.5 |

En C, el costo es 4·1·(1+4/20) + 2·4·(1+4/20) + 2·2·(1+4/20) = 19.2. Se consumen 4·1 + 2·3 + 2·2 = 14 movimientos. La mediana es 0 y la polarización es 18·0 + 2·0.25 = 0.5. MiniZinc con HiGHS devuelve esta salida y el estado OPTIMAL_SOLUTION.

También puede justificarse el óptimo sin depender de esa certificación. Las distancias entre valores distintos son al menos 0.25. Una polarización menor que 0.5, calculada con una mediana elegida entre los valores de opinión, exigiría que al menos 19 personas compartieran esa opinión. Para una mayoría en 2, 3, 4 o 5, las cotas inferiores de costo son respectivamente 15·2.4 = 36, 19·2.2 = 41.8, 15·4.8 = 72 y 19·5.4 = 102.6. Todas superan el presupuesto, incluso ignorando el destino de las personas restantes.

Solo queda una mayoría en la opinión 1. El consenso en 1 cuesta 4·1.2 + 4·4.8 = 24. Para una polarización de 0.25, la distribución tendría que ser (19,1,0,0,0). Si la persona que termina en 2 proviene de 1, 2 o 4, el costo total es respectivamente 27.2, 22.8 o 21.6. Todos superan 20. Por tanto, no existe una polarización inferior a 0.5 y la salida C es óptima.

### 2.11. Correspondencia con el código y alcance de esta entrega

| Notación | Nombre en Proyecto.mzn |
| --- | --- |
| x[i,j] | x[i,j] |
| q[j] | poblacion_final[j] |
| z[k] | mediana_elegida[k] |
| t[j,k] | poblacion_seleccionada[j,k] |
| A[i,j] | costo_escalado[i,j] |
| P | polarizacion |

Esta entrega desarrolla las secciones 1 y 2 asignadas a la persona 1 y añade una implementación ejecutable de referencia para validar el modelo. Atiende el criterio de formulación de 24 puntos: parámetros, variables, restricciones, función objetivo e identificación del tipo de programación. No constituye el informe completo ni cubre por sí sola los 100 puntos del proyecto. Las secciones 3 a 8, los árboles de Branch and Bound, el análisis experimental completo, las cinco instancias de reto, la GUI, el video y la sustentación deben integrarse mediante los responsables acordados.

### Referencias

1. Enunciado «El Problema de Minimizar la Polarización presente en una Población (MinPol)», Proyecto de curso, Análisis de Algoritmos II, 24 de noviembre de 2026. Secciones 2.3, 2.4, 3, 3.1 y 3.2.
2. Rúbrica suministrada con el proyecto: criterio «Usa técnicas de programación lineal/entera/mixta para modelar/solucionar problemas ...» (24 puntos).
3. MiniZinc Handbook, «Solving Technologies and Solver Backends»: https://docs.minizinc.dev/en/stable/solvers.html
