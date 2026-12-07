import itertools
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest
from fractions import Fraction


RAIZ = Path(__file__).resolve().parents[1]
MINIZINC = os.environ.get("MINIZINC", shutil.which("minizinc"))


def fraccion(valor):
    return Fraction(str(valor))


def distribuciones(total, cantidad):
    if cantidad == 1:
        yield (total,)
        return
    for primero in range(total + 1):
        for resto in distribuciones(total - primero, cantidad - 1):
            yield (primero,) + resto


def evaluar(datos, matriz):
    m = len(datos["p"])
    n = sum(datos["p"])
    if len(matriz) != m or any(len(fila) != m for fila in matriz):
        raise ValueError("Dimensiones incorrectas")
    for i, fila in enumerate(matriz):
        if any(type(valor) is not int or valor < 0 for valor in fila):
            raise ValueError("Los movimientos deben ser enteros no negativos")
        if sum(fila) != datos["p"][i]:
            raise ValueError("No se conserva la poblacion de origen")
    costo = Fraction(0)
    movimientos = 0
    for i, j in itertools.product(range(m), repeat=2):
        unitario = fraccion(datos["c"][i][j]) * (1 + Fraction(datos["p"][i], n))
        if datos["p"][j] == 0:
            unitario += fraccion(datos["ce"][j])
        costo += unitario * matriz[i][j]
        movimientos += abs(j - i) * matriz[i][j]
    if costo > fraccion(datos["ct"]) or movimientos > datos["maxM"]:
        raise ValueError("Se supera el presupuesto o los movimientos")
    final = [sum(matriz[i][j] for i in range(m)) for j in range(m)]
    opiniones = sorted(fraccion(datos["v"][j]) for j in range(m) for _ in range(final[j]))
    mediana = (opiniones[(n - 1) // 2] + opiniones[n // 2]) / 2
    polarizacion = sum(abs(opinion - mediana) for opinion in opiniones)
    return final, costo, movimientos, polarizacion


def optimo_exhaustivo(datos):
    opciones = [list(distribuciones(total, len(datos["p"]))) for total in datos["p"]]
    mejor = None
    for matriz in itertools.product(*opciones):
        try:
            polarizacion = evaluar(datos, matriz)[3]
        except ValueError:
            continue
        if mejor is None or polarizacion < mejor:
            mejor = polarizacion
    return mejor


def texto_dzn(datos):
    m = len(datos["p"])
    lineas = [f"n = {sum(datos['p'])};", f"m = {m};"]
    for nombre in ("p", "v", "ce"):
        lineas.append(f"{nombre} = {json.dumps(datos[nombre])};")
    costos = ",".join(str(valor) for fila in datos["c"] for valor in fila)
    lineas.append(f"c = array2d(1..m, 1..m, [{costos}]);")
    lineas.extend([f"ct = {datos['ct']};", f"maxM = {datos['maxM']};"])
    return "\n".join(lineas)


def ejecutar(texto):
    if not MINIZINC:
        raise RuntimeError("Instale MiniZinc o defina la variable MINIZINC con su ejecutable")
    with tempfile.TemporaryDirectory() as carpeta:
        entrada = Path(carpeta) / "datos.dzn"
        entrada.write_text(texto, encoding="utf-8")
        return subprocess.run(
            [MINIZINC, "--solver", "highs", "--json-stream", str(RAIZ / "Proyecto.mzn"), str(entrada)],
            capture_output=True, text=True, encoding="utf-8", timeout=45,
        )


def resolver(datos):
    proceso = ejecutar(texto_dzn(datos))
    if proceso.returncode != 0:
        raise RuntimeError(proceso.stdout + proceso.stderr)
    eventos = [json.loads(linea) for linea in proceso.stdout.splitlines() if linea.strip()]
    estados = [evento["status"] for evento in eventos if evento["type"] == "status"]
    if "OPTIMAL_SOLUTION" not in estados:
        raise RuntimeError("No se certifico el optimo: " + proceso.stdout)
    soluciones = [evento for evento in eventos if evento["type"] == "solution"]
    return json.loads(soluciones[-1]["output"]["default"])


class PruebasModelo(unittest.TestCase):
    def comprobar(self, datos, esperado=None):
        solucion = resolver(datos)
        m = len(datos["p"])
        self.assertEqual(len(solucion["x"]), m * m)
        matriz = [solucion["x"][i*m:(i+1)*m] for i in range(m)]
        final, costo, movimientos, polarizacion = evaluar(datos, matriz)
        self.assertEqual(solucion["poblacion_final"], final)
        self.assertAlmostEqual(solucion["costo"], float(costo), places=6)
        self.assertEqual(solucion["movimientos"], movimientos)
        self.assertAlmostEqual(solucion["polarizacion"], float(polarizacion), places=6)
        k = solucion["opinion_mediana"] - 1
        self.assertTrue(0 <= k < m)
        valor = fraccion(datos["v"][k])
        a_la_izquierda = sum(final[j] for j in range(m) if fraccion(datos["v"][j]) < valor)
        a_la_derecha = sum(final[j] for j in range(m) if fraccion(datos["v"][j]) > valor)
        self.assertLessEqual(a_la_izquierda, sum(final) // 2)
        self.assertLessEqual(a_la_derecha, sum(final) // 2)
        if esperado is None:
            esperado = optimo_exhaustivo(datos)
        self.assertEqual(polarizacion, esperado)

    def test_casos_limite(self):
        casos = [
            dict(p=[1], v=[0.3], ce=[2], c=[[0]], ct=0, maxM=1),
            dict(p=[1,1], v=[0,1], ce=[0,0], c=[[0,1],[1,0]], ct=0, maxM=1),
            dict(p=[2,1], v=[0,1], ce=[0,0], c=[[0,1],[1,0]], ct=10, maxM=1),
            dict(p=[1,0,1], v=[0,0.5,1], ce=[0,10,0], c=[[0,0,20],[20,0,20],[20,0,0]], ct=0, maxM=4),
            dict(p=[1,0,1], v=[0,0.5,1], ce=[0,1,0], c=[[0,0,20],[20,0,20],[20,0,0]], ct=2, maxM=2),
            dict(p=[1,0,1], v=[0,0.5,1], ce=[0,0,0], c=[[0,0,0],[0,0,0],[0,0,0]], ct=0, maxM=1),
            dict(p=[1,2,1], v=[1,0,0.5], ce=[0,0,0], c=[[0,1,1],[1,0,1],[1,1,0]], ct=0, maxM=1),
            dict(p=[1,1,1], v=[0.5,0.5,1], ce=[0,0,0], c=[[0,1,1],[1,0,1],[1,1,0]], ct=0, maxM=1),
            dict(p=[2,0], v=[0.1,0.9], ce=[0,0.1], c=[[0,0.1],[0.2,0]], ct=0.3, maxM=1),
            dict(p=[2,1], v=[0,1], ce=[0,0], c=[[0,1],[1,0]], ct=1.3, maxM=2),
            dict(p=[2,1], v=[0,1], ce=[0,0], c=[[0,1],[1,0]], ct=1.34, maxM=2),
        ]
        for numero, datos in enumerate(casos):
            with self.subTest(caso=numero):
                self.comprobar(datos)

    def test_instancias_aleatorias(self):
        generador = random.Random(2026)
        for numero in range(12):
            m = generador.randint(2, 3)
            p = [0] * m
            for _ in range(generador.randint(1, 4)):
                p[generador.randrange(m)] += 1
            datos = dict(
                p=p, v=[generador.choice([0,0.25,0.5,0.75,1]) for _ in range(m)],
                ce=[generador.randint(0, 3) for _ in range(m)],
                c=[[0 if i == j else generador.choice([0,0.5,1,2,4]) for j in range(m)] for i in range(m)],
                ct=generador.randint(0, 8), maxM=generador.randint(1, 6),
            )
            with self.subTest(caso=numero):
                self.comprobar(datos)

    def test_ejemplo_enunciado(self):
        datos = dict(
            p=[12,4,0,4,0], v=[0,0.25,0.5,0.75,1], ce=[1,2,1,1,3],
            c=[[0,2,4,5,7],[1,0,3,4,6],[3,2,0,2,4],[4,2,1,0,2],[8,5,3,2,0]],
            ct=20, maxM=18,
        )
        self.comprobar(datos, Fraction(1, 2))
        salidas = [
            ([[12,0,0,0,0],[0,4,0,0,0],[0,0,0,0,0],[0,0,0,4,0],[0,0,0,0,0]], (0,0,4)),
            ([[12,0,0,0,0],[4,0,0,0,0],[0,0,0,0,0],[0,0,0,4,0],[0,0,0,0,0]], (Fraction(24,5),4,3)),
            ([[12,0,0,0,0],[4,0,0,0,0],[0,0,0,0,0],[2,2,0,0,0],[0,0,0,0,0]], (Fraction(96,5),14,Fraction(1,2))),
        ]
        for matriz, esperado in salidas:
            with self.subTest(matriz=matriz):
                self.assertEqual(evaluar(datos, matriz)[1:], esperado)

    def test_entradas_invalidas(self):
        base = dict(p=[1,1], v=[0,1], ce=[0,0], c=[[0,1],[1,0]], ct=1, maxM=1)
        cambios = [
            ("n = 2;", "n = 3;"), ("n = 2;", "n = 0;"),
            ("p = [1, 1];", "p = [-1, 3];"),
            ("v = [0, 1];", "v = [0, 1.1];"),
            ("ce = [0, 0];", "ce = [-1, 0];"),
            ("[0,1,1,0]", "[0,-1,1,0]"),
            ("[0,1,1,0]", "[1,1,1,0]"),
            ("ct = 1;", "ct = -1;"), ("maxM = 1;", "maxM = 0;"),
            ("v = [0, 1];", "v = [0];"), ("m = 2;", "m = 0;"),
        ]
        for original, cambio in cambios:
            with self.subTest(cambio=cambio):
                texto = texto_dzn(base)
                self.assertIn(original, texto)
                proceso = ejecutar(texto.replace(original, cambio))
                self.assertNotEqual(proceso.returncode, 0)

    def test_verificador_rechaza_soluciones_invalidas(self):
        datos = dict(p=[1,1], v=[0,1], ce=[0,0], c=[[0,2],[2,0]], ct=0, maxM=1)
        for matriz in ([[1,1],[0,1]], [[-1,2],[0,1]], [[0,1],[0,1]], [[1.0,0],[0,1]], [[1]]):
            with self.subTest(matriz=matriz), self.assertRaises(ValueError):
                evaluar(datos, matriz)


if __name__ == "__main__":
    unittest.main()
