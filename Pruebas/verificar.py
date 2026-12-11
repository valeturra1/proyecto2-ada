"""Verificación independiente del modelo MinPol sobre datos numéricos literales."""

import argparse
import json
import re
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


TOL = Fraction("0.000001")
NUMERO = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
ALIAS = {"costo": "c", "C": "c", "MaxMovs": "maxM"}


def lista(texto, convertir):
    partes = [parte.strip() for parte in texto.strip().split(",")]
    if any(not re.fullmatch(NUMERO, parte) for parte in partes):
        raise ValueError("Se esperaba una lista de números literales")
    return tuple(map(convertir, partes))


@dataclass(frozen=True)
class Instancia:
    n: int
    m: int
    p: tuple
    v: tuple
    ce: tuple
    c: tuple
    ct: Fraction
    maxM: int

    @property
    def costos(self):
        return tuple(
            self.c[i][j] * (1 + Fraction(self.p[i], self.n))
            + (self.ce[j] if self.p[j] == 0 else 0)
            for i in range(self.m) for j in range(self.m)
        )


def leer_dzn(texto):
    texto = re.sub(r"/\*.*?\*/|%[^\n]*", "", texto, flags=re.S)
    campos = {}
    for asignacion in filter(str.strip, texto.split(";")):
        nombre, valor = map(str.strip, asignacion.split("=", 1))
        nombre = ALIAS.get(nombre, nombre)
        if nombre in campos:
            raise ValueError(f"Parámetro duplicado: {nombre}")
        campos[nombre] = valor
    if campos.keys() != {"n", "m", "p", "v", "ce", "c", "ct", "maxM"}:
        raise ValueError("El DZN debe proporcionar n, m, p, v, ce, c, ct y maxM")

    def vector(nombre, convertir=Fraction):
        return lista(campos[nombre].removeprefix("[").removesuffix("]"), convertir)

    matriz = re.fullmatch(r"\[\s*\|(.*)\|\s*\]", campos["c"], flags=re.S)
    if matriz is None:
        raise ValueError("Se esperaba una matriz [| ... |] para c")
    datos = Instancia(
        int(campos["n"]), int(campos["m"]), vector("p", int), vector("v"),
        vector("ce"), tuple(lista(fila, Fraction) for fila in matriz[1].split("|")),
        Fraction(campos["ct"]), int(campos["maxM"]),
    )
    n, m = datos.n, datos.m
    if min(n, m, datos.maxM) <= 0 or datos.ct < 0:
        raise ValueError("Dominios inválidos para n, m, ct o maxM")
    if any(len(vector) != m for vector in (datos.p, datos.v, datos.ce, datos.c, *datos.c)):
        raise ValueError("Dimensiones inconsistentes con m")
    if sum(datos.p) != n or min(datos.p) < 0:
        raise ValueError("Distribución inicial inválida")
    if min(datos.v) < 0 or max(datos.v) > 1 or min(datos.ce) < 0:
        raise ValueError("Valores de opinión o cargos adicionales fuera de rango")
    if any(min(fila) < 0 or fila[i] != 0 for i, fila in enumerate(datos.c)):
        raise ValueError("La matriz de costos debe ser no negativa y tener diagonal cero")
    return datos


def centro_y_polarizacion(datos, poblacion):
    """Calcula las posiciones centrales sin expandir una entrada por persona."""
    posiciones = sorted(zip(datos.v, poblacion))
    acumulada = 0
    centros = []
    for valor, cantidad in posiciones:
        acumulada += cantidad
        while len(centros) < 2 and acumulada > (datos.n - 1 + len(centros)) // 2:
            centros.append(valor)
        if len(centros) == 2:
            break
    inferior, superior = centros
    mediana = (inferior + superior) / 2
    polarizacion = sum(cantidad * abs(valor - mediana) for valor, cantidad in posiciones)
    return inferior, superior, polarizacion


def evaluar(datos, x):
    m = datos.m
    if not isinstance(x, list) or len(x) != m * m:
        raise ValueError("x debe ser una lista aplanada de m² entradas")
    if any(type(valor) is not int or valor < 0 for valor in x):
        raise ValueError("x debe contener enteros no negativos")
    if any(sum(x[i*m:(i+1)*m]) != datos.p[i] for i in range(m)):
        raise ValueError("Las filas de x deben conservar la población de cada origen")

    poblacion = [sum(x[j::m]) for j in range(m)]
    costo = sum(c * cantidad for c, cantidad in zip(datos.costos, x))
    movimientos = sum(abs(k // m - k % m) * cantidad for k, cantidad in enumerate(x))
    inferior, superior, polarizacion = centro_y_polarizacion(datos, poblacion)
    return {
        "x": x, "poblacion_final": poblacion, "costo": costo,
        "movimientos": movimientos, "polarizacion": polarizacion,
        "mediana_convencional": (inferior + superior) / 2,
        "personas_trasladadas": datos.n - sum(x[i*m+i] for i in range(m)),
    }, inferior, superior


def cerca(valor, esperado):
    try:
        return type(valor) in (int, float, Fraction) and abs(Fraction(str(valor)) - esperado) <= TOL
    except (ValueError, OverflowError):
        return False


def verificar(datos, salida):
    if not isinstance(salida, dict):
        raise ValueError("Se esperaba un objeto JSON de solución")
    calculado, inferior, superior = evaluar(datos, salida.get("x"))
    if calculado["costo"] > datos.ct + TOL:
        raise ValueError("La solución excede el presupuesto")
    if calculado["movimientos"] > datos.maxM:
        raise ValueError("La solución excede los movimientos ponderados")
    indice = salida.get("opinion_mediana")
    if type(indice) is not int or not 1 <= indice <= datos.m:
        raise ValueError("Índice de mediana inválido")
    valor = datos.v[indice - 1]
    if not inferior <= valor <= superior:
        raise ValueError("La opinión informada no es una mediana de la distribución")
    calculado["valor_mediana_elegida"] = valor
    for campo in ("polarizacion", "costo", "mediana_convencional", "valor_mediana_elegida"):
        if not cerca(salida.get(campo), calculado[campo]):
            raise ValueError(f"Valor incorrecto o ausente para {campo}")
    for campo in ("movimientos", "personas_trasladadas"):
        if type(salida.get(campo)) is not int or salida[campo] != calculado[campo]:
            raise ValueError(f"Valor incorrecto o ausente para {campo}")
    poblacion = salida.get("poblacion_final")
    if (not isinstance(poblacion, list) or any(type(q) is not int for q in poblacion)
            or poblacion != calculado["poblacion_final"]):
        raise ValueError("Población final incorrecta o ausente")
    return calculado


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instancia", type=Path)
    parser.add_argument("solucion", type=Path, help="Objeto JSON emitido por Proyecto.mzn")
    args = parser.parse_args()
    try:
        datos = leer_dzn(args.instancia.read_text(encoding="utf-8"))
        salida = json.loads(args.solucion.read_text(encoding="utf-8"))
        resultado = verificar(datos, salida)
    except (ValueError, OSError) as error:
        parser.exit(1, f"Verificación fallida. {error}\n")
    print(f"Solución factible. Polarización recalculada: {float(resultado['polarizacion']):.12g}")


if __name__ == "__main__":
    main()
