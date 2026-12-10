% Parámetros de entrada
int: n;
int: m;
set of int: Opiniones = 1..m;
array[Opiniones] of int: p;
array[Opiniones] of float: v;
array[Opiniones] of float: ce;
array[Opiniones, Opiniones] of float: c;
float: ct;
int: maxM;

% Validación de parámetros
constraint assert(n > 0, "n debe ser positivo");
constraint assert(m > 0, "m debe ser positivo");
constraint assert(forall(i in Opiniones)(p[i] >= 0 /\ p[i] <= n), "p fuera de rango");
constraint assert(sum(p) = n, "La suma de p debe ser n");
constraint assert(forall(i in Opiniones)(v[i] >= 0.0 /\ v[i] <= 1.0), "v fuera de [0,1]");
constraint assert(forall(i in Opiniones)(ce[i] >= 0.0), "ce debe ser no negativo");
constraint assert(forall(i,j in Opiniones)(c[i,j] >= 0.0), "c debe ser no negativo");
constraint assert(forall(i in Opiniones)(c[i,i] = 0.0), "La diagonal de c debe ser cero");
constraint assert(ct >= 0.0, "ct debe ser no negativo");
constraint assert(maxM > 0, "maxM debe ser positivo");

% Cálculo de costos escalados
% Multiplicar por n evita dividir por n en los coeficientes. Se escala también el presupuesto.
% Si el destino estaba vacío al inicio, se suma el costo extra por persona.
array[Opiniones, Opiniones] of float: costo_escalado =
    array2d(Opiniones, Opiniones, [
        c[i,j] * (n + p[i]) + (if p[j] = 0 then n * ce[j] else 0.0 endif)
        | i,j in Opiniones
    ]);

% Variables de decisión y variables auxiliares
% x[i,i] cuenta a las personas que conservan su opinión.
array[Opiniones, Opiniones] of var 0..n: x;
% La auxiliar poblacion_final resume las columnas de x.
array[Opiniones] of var 0..n: poblacion_final;
% La decisión binaria mediana_elegida identifica una opinión.
array[Opiniones] of var 0..1: mediana_elegida;

% Variables auxiliares
array[Opiniones, Opiniones] of var 0.0..int2float(n): poblacion_seleccionada;
var 0.0..int2float(n): polarizacion;

% Restricciones de distribución y conservación de población
% Cada fila reparte la población inicial del origen. Cada columna suma la población final del destino.
constraint forall(i in Opiniones)(sum(j in Opiniones)(x[i,j]) = p[i]);
constraint forall(i,j in Opiniones)(x[i,j] <= p[i]);
constraint forall(j in Opiniones)(poblacion_final[j] = sum(i in Opiniones)(x[i,j]));
constraint sum(poblacion_final) = n;

% Restricción presupuestal
constraint sum(i,j in Opiniones)(costo_escalado[i,j] * x[i,j]) <= n * ct;

% Restricción de movimientos
% Cada traslado cuenta una persona y consume abs(j-i) movimientos ponderados.
constraint sum(i,j in Opiniones)(abs(j-i) * x[i,j]) <= maxM;

% Selección de la mediana
% Para n par, cualquier valor entre las dos posiciones centrales da la misma suma
% de distancias absolutas, incluido su promedio. Para n impar, se elige el valor central.
constraint sum(mediana_elegida) = 1;

constraint forall(k in Opiniones)(
    sum(j in Opiniones where v[j] < v[k])(poblacion_final[j])
    <= n div 2 + n * (1 - mediana_elegida[k])
);
constraint forall(k in Opiniones)(
    sum(j in Opiniones where v[j] > v[k])(poblacion_final[j])
    <= n div 2 + n * (1 - mediana_elegida[k])
);

% Linealización mediante Big M
% n acota cada población final. La auxiliar vale esa población para la mediana
% elegida y cero para las demás, evitando un producto entre variables.
constraint forall(j,k in Opiniones)(
    poblacion_seleccionada[j,k] <= poblacion_final[j] /\
    poblacion_seleccionada[j,k] <= n * mediana_elegida[k] /\
    poblacion_seleccionada[j,k] >= poblacion_final[j] - n * (1 - mediana_elegida[k])
);

% Función objetivo
constraint polarizacion = sum(j,k in Opiniones)(
    abs(v[j] - v[k]) * poblacion_seleccionada[j,k]
);

solve minimize polarizacion;

% Salida del modelo
output let {
    int: indice_mediana = fix(sum(k in Opiniones)(k * mediana_elegida[k])),
    % Frecuencia acumulada por valor, incluso si los índices no están ordenados.
    array[Opiniones] of int: acumulada = [
        sum(j in Opiniones where v[j] <= v[k])(fix(poblacion_final[j]))
        | k in Opiniones
    ],
    int: posicion_inferior = n div 2 + n mod 2,
    int: posicion_superior = n div 2 + 1,
    float: valor_inferior = min([v[k] | k in Opiniones where acumulada[k] >= posicion_inferior]),
    float: valor_superior = min([v[k] | k in Opiniones where acumulada[k] >= posicion_superior])
} in [
    "{\"x\":", show(array1d(x)),
    ",\"poblacion_final\":", show(poblacion_final),
    ",\"opinion_mediana\":", show(indice_mediana),
    ",\"polarizacion\":", show(polarizacion),
    ",\"costo\":", show(sum(i,j in Opiniones)(costo_escalado[i,j] * x[i,j]) / int2float(n)),
    ",\"movimientos\":", show(sum(i,j in Opiniones)(abs(j-i) * x[i,j])),
    ",\"valor_mediana_elegida\":", show(v[indice_mediana]),
    ",\"mediana_convencional\":", show((valor_inferior + valor_superior) / 2.0),
    ",\"personas_trasladadas\":", show(n - sum(i in Opiniones)(fix(x[i,i]))), "}\n"
];
