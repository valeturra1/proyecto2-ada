int: n;
int: m;
set of int: Opiniones = 1..m;
array[Opiniones] of int: p;
array[Opiniones] of float: v;
array[Opiniones] of float: ce;
array[Opiniones, Opiniones] of float: c;
float: ct;
int: maxM;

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

array[Opiniones, Opiniones] of float: costo_escalado =
    array2d(Opiniones, Opiniones, [
        c[i,j] * (n + p[i]) + (if p[j] = 0 then n * ce[j] else 0.0 endif)
        | i,j in Opiniones
    ]);

array[Opiniones, Opiniones] of var 0..n: x;
array[Opiniones] of var 0..n: poblacion_final;
array[Opiniones] of var 0..1: mediana_elegida;
array[Opiniones, Opiniones] of var 0.0..int2float(n): poblacion_seleccionada;
var 0.0..int2float(n): polarizacion;

constraint forall(i in Opiniones)(sum(j in Opiniones)(x[i,j]) = p[i]);
constraint forall(i,j in Opiniones)(x[i,j] <= p[i]);
constraint forall(j in Opiniones)(poblacion_final[j] = sum(i in Opiniones)(x[i,j]));
constraint sum(poblacion_final) = n;
constraint sum(i,j in Opiniones)(costo_escalado[i,j] * x[i,j]) <= n * ct;
constraint sum(i,j in Opiniones)(abs(j-i) * x[i,j]) <= maxM;
constraint sum(mediana_elegida) = 1;

constraint forall(k in Opiniones)(
    sum(j in Opiniones where v[j] < v[k])(poblacion_final[j])
    <= n div 2 + n * (1 - mediana_elegida[k])
);
constraint forall(k in Opiniones)(
    sum(j in Opiniones where v[j] > v[k])(poblacion_final[j])
    <= n div 2 + n * (1 - mediana_elegida[k])
);

constraint forall(j,k in Opiniones)(
    poblacion_seleccionada[j,k] <= poblacion_final[j] /\
    poblacion_seleccionada[j,k] <= n * mediana_elegida[k] /\
    poblacion_seleccionada[j,k] >= poblacion_final[j] - n * (1 - mediana_elegida[k])
);
constraint polarizacion = sum(j,k in Opiniones)(
    abs(v[j] - v[k]) * poblacion_seleccionada[j,k]
);

solve minimize polarizacion;

output [
    "{\"x\":", show(array1d(x)),
    ",\"poblacion_final\":", show(poblacion_final),
    ",\"opinion_mediana\":", show(sum(k in Opiniones)(k * mediana_elegida[k])),
    ",\"polarizacion\":", show(polarizacion),
    ",\"costo\":", show(sum(i,j in Opiniones)(costo_escalado[i,j] * x[i,j]) / int2float(n)),
    ",\"movimientos\":", show(sum(i,j in Opiniones)(abs(j-i) * x[i,j])), "}\n"
];
