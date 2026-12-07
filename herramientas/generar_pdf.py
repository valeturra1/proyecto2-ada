import argparse
import os
from pathlib import Path
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether


RAIZ = Path(__file__).resolve().parents[1]


def texto_pdf(texto):
    return escape(texto).replace("∈", '<font name="Symbol">∈</font>')


def crear_estilos(fuente, negrita):
    pdfmetrics.registerFont(TTFont("Texto", str(fuente)))
    pdfmetrics.registerFont(TTFont("TextoNegrita", str(negrita)))
    estilos = getSampleStyleSheet()
    estilos.add(ParagraphStyle("Cuerpo", fontName="Texto", fontSize=10, leading=14, spaceAfter=8))
    estilos.add(ParagraphStyle("Titulo", fontName="TextoNegrita", fontSize=21, leading=26, spaceAfter=14, textColor=colors.HexColor("#17334f")))
    estilos.add(ParagraphStyle("Seccion", fontName="TextoNegrita", fontSize=15, leading=19, spaceBefore=15, spaceAfter=9, keepWithNext=True))
    estilos.add(ParagraphStyle("Subseccion", fontName="TextoNegrita", fontSize=11, leading=15, spaceBefore=10, spaceAfter=7, keepWithNext=True))
    estilos.add(ParagraphStyle("Formula", fontName="Texto", fontSize=9, leading=13, leftIndent=8, spaceAfter=4))
    estilos.add(ParagraphStyle("Celda", fontName="Texto", fontSize=8, leading=11))
    estilos.add(ParagraphStyle("Cabecera", fontName="TextoNegrita", fontSize=8, leading=11, textColor=colors.white))
    estilos.add(ParagraphStyle("Pie", fontName="Texto", fontSize=8, alignment=TA_CENTER))
    return estilos


def tabla(lineas, estilos, ancho):
    filas = [[celda.strip() for celda in linea.strip().strip("|").split("|")] for linea in lineas]
    filas = [fila for fila in filas if not all(re.fullmatch(r"[-: ]+", celda) for celda in fila)]
    cantidad = len(filas[0])
    if cantidad == 6:
        proporciones = [0.09, 0.35, 0.22, 0.10, 0.12, 0.12]
    elif cantidad == 3:
        proporciones = [0.16, 0.23, 0.61]
    else:
        proporciones = [1 / cantidad] * cantidad
    contenido = []
    for i, fila in enumerate(filas):
        estilo = estilos["Cabecera"] if i == 0 else estilos["Celda"]
        contenido.append([Paragraph(texto_pdf(celda), estilo) for celda in fila])
    resultado = Table(contenido, colWidths=[ancho * valor for valor in proporciones], repeatRows=1, hAlign="LEFT")
    resultado.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17334f")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f0f4f8"), colors.white]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.HexColor("#17334f")),
    ]))
    return resultado


def contenido(texto, estilos, ancho):
    lineas = texto.splitlines()
    elementos = []
    i = 0
    while i < len(lineas):
        linea = lineas[i]
        if not linea.strip():
            i += 1
            continue
        if linea.startswith("|"):
            bloque = []
            while i < len(lineas) and lineas[i].startswith("|"):
                bloque.append(lineas[i])
                i += 1
            elementos.extend([tabla(bloque, estilos, ancho), Spacer(1, 9)])
            continue
        if linea.startswith("    "):
            formulas = []
            while i < len(lineas) and lineas[i].startswith("    "):
                formulas.append(Paragraph(texto_pdf(lineas[i].strip()), estilos["Formula"]))
                i += 1
            if elementos and isinstance(elementos[-1], Paragraph) and elementos[-1].style.name == "Subseccion":
                formulas.insert(0, elementos.pop())
            elementos.extend([KeepTogether(formulas), Spacer(1, 5)])
            continue
        estilo = "Cuerpo"
        for prefijo, nombre in [("### ", "Subseccion"), ("## ", "Seccion"), ("# ", "Titulo")]:
            if linea.startswith(prefijo):
                linea = linea[len(prefijo):]
                estilo = nombre
                break
        elementos.append(Paragraph(texto_pdf(linea), estilos[estilo]))
        i += 1
    return elementos


def pie(canvas, documento):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#d4dce5"))
    canvas.line(2 * cm, 1.65 * cm, A4[0] - 2 * cm, 1.65 * cm)
    canvas.setFont("Texto", 8)
    canvas.setFillColor(colors.HexColor("#526477"))
    canvas.drawString(2 * cm, 1.15 * cm, "MinPol | Introducción y modelo matemático")
    canvas.drawRightString(A4[0] - 2 * cm, 1.15 * cm, str(documento.page))
    canvas.restoreState()


def main():
    fuentes = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument("--fuente", type=Path, default=fuentes / "arial.ttf")
    argumentos.add_argument("--negrita", type=Path, default=fuentes / "arialbd.ttf")
    opciones = argumentos.parse_args()
    estilos = crear_estilos(opciones.fuente, opciones.negrita)
    salida = RAIZ / "output" / "pdf" / "Informe_Persona1.pdf"
    salida.parent.mkdir(parents=True, exist_ok=True)
    documento = SimpleDocTemplate(
        str(salida), pagesize=A4, rightMargin=2 * cm, leftMargin=2 * cm,
        topMargin=1.8 * cm, bottomMargin=2.1 * cm,
        title="MinPol: introducción y modelo matemático", author="Valeturra1",
    )
    texto = (RAIZ / "Informe" / "persona1.md").read_text(encoding="utf-8")
    documento.build(contenido(texto, estilos, A4[0] - 4 * cm), onFirstPage=pie, onLaterPages=pie)
    print(salida)


if __name__ == "__main__":
    main()
