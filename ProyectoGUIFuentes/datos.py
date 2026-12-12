import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from decimal import Decimal, Inexact, localcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from Pruebas.verificar import NUMERO, leer_dzn, verificar


RAIZ = Path(__file__).resolve().parents[1]
MODELO = RAIZ / "Proyecto.mzn"
ARCHIVO_DZN = RAIZ / "DatosProyecto" / "DatosProyecto.dzn"
EJEMPLO = ARCHIVO_DZN.with_name("ejemplo_enunciado.mpl")
LIMITE_SEGUNDOS = 60


@dataclass
class Resultado:
    estado: str
    solucion: dict | None = None
    detalle: str = ""


def leer_mpl(texto):
    return leer_campos(texto.rstrip().splitlines())


def leer_campos(lineas):
    if len(lineas) < 2:
        raise ValueError("Se necesitan las primeras dos líneas con n y m.")
    n = entero(lineas[0].strip(), "n (personas)")
    m = entero(lineas[1].strip(), "m (opiniones)")
    if m < 1:
        raise ValueError("m debe ser mayor que cero.")
    if len(lineas) != m + 7:
        raise ValueError(f"Para m = {m} se esperan {m} filas de costos y {m + 7} líneas en total.")

    def vector(linea, nombre, patron):
        valores = [valor.strip() for valor in linea.split(",")]
        if len(valores) != m or any(not re.fullmatch(patron, valor) for valor in valores):
            raise ValueError(f"{nombre} debe tener {m} números del tipo indicado, separados por comas.")
        return ", ".join(valores)

    p = vector(lineas[2], "p (enteros)", r"[+-]?[0-9]+")
    v = vector(lineas[3], "v (reales)", NUMERO)
    ce = vector(lineas[4], "ce (reales)", NUMERO)
    c = " | ".join(vector(fila, f"c (fila {i}, reales)", NUMERO)
                   for i, fila in enumerate(lineas[5:-2], start=1))
    ct = lineas[-2].strip()
    if not re.fullmatch(NUMERO, ct):
        raise ValueError("ct (presupuesto) debe ser un número real.")
    max_m = entero(lineas[-1].strip(), "maxM (límite de movimientos)")
    return leer_dzn(f"n={n}; m={m}; p=[{p}]; v=[{v}]; ce=[{ce}]; c=[|{c}|]; ct={ct}; maxM={max_m};")


def entero(texto, nombre):
    if not re.fullmatch(r"[+-]?[0-9]+", texto):
        raise ValueError(f"{nombre} debe ser un entero.")
    return int(texto)


def abrir_instancia(ruta):
    texto = ruta.read_text(encoding="utf-8-sig")
    if ruta.suffix.lower() == ".mpl":
        return leer_mpl(texto)
    if ruta.suffix.lower() == ".dzn":
        return leer_dzn(texto)
    raise ValueError("Selecciona un archivo .mpl o .dzn.")


def decimal_exacto(valor):
    # Los datos de entrada son decimales. Se conserva su precisión al exportar.
    with localcontext() as contexto:
        contexto.prec = max(28, len(str(valor.numerator)) + valor.denominator.bit_length())
        contexto.traps[Inexact] = True
        try:
            return str(Decimal(valor.numerator) / Decimal(valor.denominator))
        except Inexact as error:
            raise ValueError("Los valores reales deben escribirse como decimales finitos.") from error


def listar(valores, formato=str):
    return ", ".join(formato(valor) for valor in valores)


def a_dzn(datos):
    def real(valor):
        texto = decimal_exacto(valor)
        return texto if "." in texto or "E" in texto else texto + ".0"

    filas = "\n     | ".join(listar(fila, real) for fila in datos.c)
    return (f"n = {datos.n};\nm = {datos.m};\n"
            f"p = [{listar(datos.p)}];\nv = [{listar(datos.v, real)}];\n"
            f"ce = [{listar(datos.ce, real)}];\nc = [| {filas} |];\n"
            f"ct = {real(datos.ct)};\nmaxM = {datos.maxM};\n")


def buscar_minizinc(ruta):
    if ruta is not None:
        ejecutable = shutil.which(ruta)
    else:
        ejecutable = shutil.which("minizinc")
        if ejecutable is None and os.name == "nt":
            ejecutable = shutil.which(str(Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
                                          / "MiniZinc" / "minizinc.exe"))
    if ejecutable is None:
        raise FileNotFoundError("No se encontró MiniZinc. Instálalo con HiGHS o indica su ruta con --minizinc.")
    return str(Path(ejecutable).resolve())


def leer_resultado(datos, salida, errores="", codigo=0, tiempo_agotado=False):
    estado = "SIN_ESTADO"
    solucion = None
    for linea in salida.splitlines():
        if not linea.strip():
            continue
        try:
            mensaje = json.loads(linea)
            tipo = mensaje["type"]
            if tipo == "solution":
                solucion = json.loads(mensaje["output"]["default"])
            elif tipo == "status":
                estado = mensaje["status"]
            elif tipo == "error":
                return Resultado("ERROR", detalle=mensaje.get("message") or errores.strip())
        except (ValueError, KeyError, TypeError):
            if tiempo_agotado:
                break
            return Resultado("ERROR", detalle=errores.strip() or "MiniZinc devolvió una salida ilegible.")

    if codigo or estado == "ERROR":
        return Resultado("ERROR", detalle=errores.strip() or f"MiniZinc falló (código {codigo}).")
    if tiempo_agotado:
        estado = "LIMITE"
    if estado in {"UNSATISFIABLE", "UNBOUNDED", "UNSAT_OR_UNBOUNDED"}:
        return Resultado(estado, detalle=errores.strip())
    if solucion is None:
        if estado in {"OPTIMAL_SOLUTION", "ALL_SOLUTIONS", "SATISFIED"}:
            return Resultado("ERROR", detalle=f"MiniZinc informó {estado} pero no entregó una solución.")
        return Resultado(estado, detalle=errores.strip())

    try:
        verificada = verificar(datos, solucion)
    except ValueError as error:
        return Resultado("NO_VERIFICADA", detalle=str(error))
    verificada["opinion_mediana"] = solucion["opinion_mediana"]
    if estado not in {"OPTIMAL_SOLUTION", "LIMITE"}:
        estado = "FACTIBLE"
    return Resultado(estado, verificada)


def resolver(datos, minizinc=None, destino=ARCHIVO_DZN, segundos=LIMITE_SEGUNDOS):
    with TemporaryDirectory(prefix="minpol-", dir=destino.parent) as directorio:
        # El archivo queda disponible para el operario. Cada ejecución usa su propia copia.
        entrada = Path(directorio) / destino.name
        texto = a_dzn(datos)
        entrada.write_text(texto, encoding="utf-8")
        entrada.replace(destino)
        entrada.write_text(texto, encoding="utf-8")
        comando = [buscar_minizinc(minizinc), "--solver", "highs", "--json-stream",
                   "--time-limit", str(round(segundos * 1000)), str(MODELO), str(entrada)]
        try:
            proceso = subprocess.run(comando, capture_output=True, encoding="utf-8", errors="replace",
                                     timeout=segundos + 5,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired as error:
            salida = (error.stdout or b"").decode("utf-8", errors="replace")
            errores = (error.stderr or b"").decode("utf-8", errors="replace")
            return leer_resultado(datos, salida, errores, tiempo_agotado=True)
        return leer_resultado(datos, proceso.stdout, proceso.stderr, proceso.returncode)
