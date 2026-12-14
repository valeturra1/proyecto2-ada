"""Ejecuta la batería MinPol con MiniZinc o con la referencia independiente."""

import argparse
import csv
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
import zipfile
from functools import lru_cache
from html import escape
from pathlib import Path

from verificar import ALIAS, TOL, cerca, centro_y_polarizacion, evaluar, leer_dzn, verificar


RAIZ = Path(__file__).resolve().parents[1]
ZONA_PROPIAS = RAIZ / "MisInstancias"
LIMITE_COMBINACIONES = 150_000


def repartos(total, destinos):
    if destinos == 1:
        yield (total,)
        return
    for cantidad in range(total + 1):
        for resto in repartos(total - cantidad, destinos - 1):
            yield (cantidad, *resto)


def referencia(datos, inicial):
    """Enumera las composiciones por origen, podando excesos de recursos."""
    m = datos.m
    filas_posibles = [math.comb(p + m - 1, m - 1) for p in datos.p]
    if sum(filas_posibles) > LIMITE_COMBINACIONES:
        return "solo línea base", inicial["polarizacion"], 0

    costos = datos.costos
    opciones = []
    for i, cantidad in enumerate(datos.p):
        if cantidad == 0:
            continue
        fila = []
        for reparto in repartos(cantidad, m):
            costo = sum(costos[i*m+j] * q for j, q in enumerate(reparto) if q)
            movimientos = sum(abs(i - j) * q for j, q in enumerate(reparto))
            if costo <= datos.ct and movimientos <= datos.maxM:
                fila.append((reparto, costo, movimientos))
        opciones.append(fila)
        if math.prod(map(len, opciones)) > LIMITE_COMBINACIONES:
            return "solo línea base", inicial["polarizacion"], 0

    mejor = inicial["polarizacion"]
    factibles = 0

    @lru_cache(maxsize=4096)
    def polarizacion(poblacion):
        return centro_y_polarizacion(datos, poblacion)[2]

    def buscar(origen, acumulada, presupuesto, movimientos):
        nonlocal mejor, factibles
        if origen == len(opciones):
            factibles += 1
            mejor = min(mejor, polarizacion(acumulada))
            return
        for reparto, costo, distancia in opciones[origen]:
            if costo <= presupuesto and distancia <= movimientos:
                buscar(origen + 1, tuple(a + b for a, b in zip(acumulada, reparto)),
                       presupuesto - costo, movimientos - distancia)

    buscar(0, (0,) * m, datos.ct, datos.maxM)
    return "óptimo exacto", mejor, factibles


def instancias(archivo_zip):
    for ruta in sorted(ZONA_PROPIAS.glob("*.dzn")):
        yield "propia", ruta.stem, ruta.read_text(encoding="utf-8")
    ejemplo = RAIZ / "DatosProyecto" / "ejemplo_enunciado.dzn"
    yield "enunciado", ejemplo.stem, ejemplo.read_text(encoding="utf-8")
    with zipfile.ZipFile(archivo_zip) as archivo:
        nombres = [nombre for nombre in archivo.namelist()
                   if nombre.startswith("dzn/") and nombre.endswith(".dzn")]
        for nombre in sorted(nombres, key=lambda ruta: int(re.search(r"\d+", Path(ruta).stem)[0])):
            yield "profesor", Path(nombre).stem, archivo.read(nombre).decode("utf-8-sig")


def ejecutar_minizinc(texto, ejecutable, solver, segundos, directorio):
    texto = re.sub(r"(?m)^(\s*)(costo|C|MaxMovs)(?=\s*=)",
                   lambda m: m[1] + ALIAS[m[2]], texto)
    ruta = directorio / "entrada.dzn"
    ruta.write_text(texto, encoding="utf-8")
    comando = [ejecutable, "--solver", solver, "--json-stream", "--statistics",
               "--time-limit", str(round(segundos * 1000)), str(RAIZ / "Proyecto.mzn"), str(ruta)]
    inicio = time.perf_counter()
    try:
        proceso = subprocess.run(comando, capture_output=True, text=True, encoding="utf-8",
                                 timeout=segundos + 5)
        salida, errores, codigo = proceso.stdout, proceso.stderr, proceso.returncode
        estado = "SIN_ESTADO" if codigo == 0 else "ERROR"
    except subprocess.TimeoutExpired as error:
        salida = (error.stdout or b"").decode("utf-8", errors="replace")
        errores = (error.stderr or b"").decode("utf-8", errors="replace")
        estado = "LIMITE_PROCESO"
    tiempo = time.perf_counter() - inicio

    soluciones = []
    diagnosticos = []
    for linea in salida.splitlines():
        try:
            mensaje = json.loads(linea)
            tipo = mensaje.get("type")
            if tipo == "solution":
                contenido = mensaje["output"]["default"]
                soluciones.append(json.loads(contenido))
            elif tipo == "status" and estado not in {"ERROR", "LIMITE_PROCESO"}:
                estado = mensaje["status"]
            elif tipo == "error":
                estado = "ERROR"
                diagnosticos.append(mensaje.get("message", linea))
        except (AttributeError, ValueError, KeyError, TypeError) as error:
            diagnosticos.append(f"Mensaje ilegible: {error}")
            if estado != "LIMITE_PROCESO":
                estado = "ERROR"

    return tiempo, estado, soluciones, salida, errores, " | ".join(diagnosticos)


def graficar(ruta, filas, titulo, unidad, series):
    """Dibuja barras horizontales para una serie o una comparación por caso."""
    ancho, origen = 880, 230
    alto = 100 + 38 * len(filas)
    maximo = max((float(fila[campo]) for fila in filas for campo, _, _ in series
                  if fila.get(campo) != ""), default=0) or 1
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" '
        f'viewBox="0 0 {ancho} {alto}" role="img">',
        f'<title>{escape(titulo)}</title>',
        f'<rect width="{ancho}" height="{alto}" fill="#fff"/>',
        '<g font-family="sans-serif" font-size="13" fill="#172b40">',
        f'<text x="20" y="26" font-size="20" font-weight="bold">{escape(titulo)}</text>',
        f'<text x="20" y="49">{escape(unidad)}</text>',
    ]
    for i, (_, etiqueta, color) in enumerate(series):
        x = 300 + 185 * i
        partes.append(f'<rect x="{x}" y="40" width="12" height="12" fill="{color}"/>')
        partes.append(f'<text x="{x + 18}" y="51">{escape(etiqueta)}</text>')
    for i, fila in enumerate(filas):
        y = 70 + 38 * i
        partes.append(f'<text x="20" y="{y + 14}">{escape(fila["instancia"])}</text>')
        for j, (campo, _, color) in enumerate(series):
            if fila[campo] == "":
                continue
            valor = float(fila[campo])
            longitud = 555 * valor / maximo
            ypos = y + 14 * j
            partes.append(f'<rect x="{origen}" y="{ypos}" width="{longitud:.2f}" height="10" fill="{color}"/>')
            partes.append(f'<text x="{origen + longitud + 6:.2f}" y="{ypos + 10}">{valor:.5g}</text>')
    ruta.write_text("\n".join([*partes, "</g></svg>"]) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, default=RAIZ.parent / "pruebas_dzn.zip")
    parser.add_argument("--salida", type=Path, default=RAIZ / "tmp" / "experimentos")
    parser.add_argument("--minizinc", default="minizinc")
    parser.add_argument("--solver", default="highs")
    parser.add_argument("--segundos", type=float, default=30)
    parser.add_argument("--solo-referencia", action="store_true")
    args = parser.parse_args()
    if not math.isfinite(args.segundos) or args.segundos < 0.001:
        parser.error("--segundos debe ser un tiempo finito de al menos un milisegundo")
    if not args.zip.is_file():
        parser.error(f"No se encontró el ZIP oficial: {args.zip}")
    ejecutable = shutil.which(args.minizinc)
    if not args.solo_referencia and ejecutable is None:
        parser.error("MiniZinc no está disponible. Usa --minizinc RUTA o --solo-referencia.")

    esperados = json.loads((ZONA_PROPIAS / "esperados.json").read_text(encoding="utf-8"))
    args.salida.mkdir(parents=True, exist_ok=True)
    if not args.solo_referencia:
        evidencia = args.salida / "logs"
        evidencia.mkdir(exist_ok=True)
        version = subprocess.run([ejecutable, "--version"], capture_output=True, text=True, check=True)
        solvers = subprocess.run([ejecutable, "--solvers"], capture_output=True, text=True, check=True)
        (args.salida / "entorno.txt").write_text(
            f"{version.stdout}\n{solvers.stdout}\nSolver: {args.solver}\n"
            f"Límite por instancia: {args.segundos} s\nSistema: {os.name}\n", encoding="utf-8")
    filas = []
    errores = 0
    with tempfile.TemporaryDirectory() as temporal:
        for origen, nombre, texto in instancias(args.zip):
            fila = dict(origen=origen, instancia=nombre, n="", m="", inicial="", referencia="",
                        objetivo_ref="", factibles_enumeradas="", referencia_ms="",
                        estado_minizinc="no ejecutado", minizinc_ms="", objetivo_minizinc="",
                        costo="", movimientos="", validacion="", detalle="")
            try:
                datos = leer_dzn(texto)
                fila.update(n=datos.n, m=datos.m)
                x = [datos.p[i] if i == j else 0 for i in range(datos.m) for j in range(datos.m)]
                inicial, _, _ = evaluar(datos, x)
                comienzo = time.perf_counter()
                categoria, objetivo, factibles = referencia(datos, inicial)
                fila.update(inicial=float(inicial["polarizacion"]), referencia=categoria,
                            objetivo_ref=float(objetivo), factibles_enumeradas=factibles or "",
                            referencia_ms=round(1000 * (time.perf_counter() - comienzo), 3))

                if origen == "propia":
                    esperado = esperados[nombre]
                    testigo, _, _ = evaluar(datos, esperado["x"])
                    if (categoria != "óptimo exacto" or not cerca(esperado["polarizacion"], objetivo)
                            or testigo["polarizacion"] != objetivo or testigo["costo"] > datos.ct
                            or testigo["movimientos"] > datos.maxM):
                        raise ValueError("La solución esperada no concuerda con la referencia exacta")

                if not args.solo_referencia:
                    tiempo, estado, soluciones, salida, stderr, detalle = ejecutar_minizinc(
                        texto, ejecutable, args.solver, args.segundos, Path(temporal))
                    (evidencia / f"{nombre}.jsonl").write_text(salida, encoding="utf-8")
                    (evidencia / f"{nombre}.stderr").write_text(stderr, encoding="utf-8")
                    fila.update(estado_minizinc=estado, minizinc_ms=round(1000 * tiempo, 3),
                                detalle=detalle)
                    if not soluciones:
                        fila["estado_minizinc"] = "INCONCLUSA"
                        raise ValueError(
                            f"Ejecución inconclusa: MiniZinc terminó con estado {estado} "
                            "sin producir soluciones"
                        )
                    if estado in {"ERROR", "UNSATISFIABLE", "UNBOUNDED", "UNSAT_OR_UNBOUNDED"}:
                        raise ValueError(f"Estado inesperado: {estado}. {detalle}".strip())
                    if soluciones:
                        for solucion in soluciones:
                            validada = verificar(datos, solucion)
                        valor = validada["polarizacion"]
                        fila.update(objetivo_minizinc=float(valor), costo=float(validada["costo"]),
                                    movimientos=validada["movimientos"], validacion="factible")
                        if estado == "OPTIMAL_SOLUTION" and valor > inicial["polarizacion"] + TOL:
                            raise ValueError("El supuesto óptimo empeora la solución sin traslados")
                        if categoria == "óptimo exacto":
                            if valor < objetivo - TOL or (
                                    estado == "OPTIMAL_SOLUTION" and not cerca(valor, objetivo)):
                                raise ValueError("El resultado contradice el óptimo exacto")
                            if cerca(valor, objetivo):
                                fila["validacion"] = "óptimo verificado independientemente"
            except (ValueError, OSError, KeyError) as error:
                errores += 1
                fila.update(validacion="error", detalle=str(error))
            filas.append(fila)
            print(f"{nombre}: {fila['referencia']} / {fila['estado_minizinc']} {fila['validacion']}",
                  flush=True)

    with (args.salida / "resultados.csv").open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]), lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)
    exactas = [fila for fila in filas if fila["referencia"] == "óptimo exacto"]
    propias = [fila for fila in exactas if fila["origen"] == "propia"]
    graficar(args.salida / "polarizacion.svg", propias, "Polarización en las cinco instancias propias",
             "Suma de distancias a la mediana",
             [("inicial", "Inicial", "#8499ac"), ("objetivo_ref", "Óptimo exacto", "#176b58")])
    if args.solo_referencia:
        graficar(args.salida / "tiempos.svg", exactas, "Tiempo de la enumeración exacta",
                 "Milisegundos por instancia", [("referencia_ms", "Referencia Python", "#275c91")])
    else:
        medidas = [fila for fila in filas if fila["minizinc_ms"] != ""]
        graficar(args.salida / "tiempos.svg", medidas, f"Tiempo de MiniZinc con {args.solver}",
                 "Milisegundos por instancia", [("minizinc_ms", "Tiempo de pared", "#275c91")])
    return bool(errores)


if __name__ == "__main__":
    raise SystemExit(main())
