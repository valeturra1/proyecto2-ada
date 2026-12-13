import argparse
import tkinter as tk
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from tkinter import filedialog, messagebox, ttk

from .datos import (ARCHIVO_DZN, EJEMPLO, LIMITE_SEGUNDOS, RAIZ, Resultado,
                    abrir_instancia, decimal_exacto, leer_campos, listar, resolver)
from .resultados import BLANCO, FONDO, SUAVE, TEXTO, VERDE, Resultados


ESTADOS = {
    "OPTIMAL_SOLUTION": "Solución óptima demostrada",
    "FACTIBLE": "Solución factible · optimalidad sin demostrar",
    "UNSATISFIABLE": "Instancia insatisfacible",
    "UNBOUNDED": "MiniZinc informó un problema no acotado",
    "UNSAT_OR_UNBOUNDED": "MiniZinc informó insatisfacibilidad o falta de cota",
    "UNKNOWN": "Estado desconocido · sin solución disponible",
    "SIN_ESTADO": "MiniZinc terminó sin informar una solución",
    "ERROR": "Error al ejecutar MiniZinc",
    "NO_VERIFICADA": "La solución no pasó la verificación",
}


class Interfaz:
    def __init__(self, ventana, minizinc):
        self.ventana = ventana
        self.minizinc = minizinc
        self.cargando = False
        self.resolviendo = False
        self.cola = Queue()
        self.controles = []
        self.campos = {nombre: tk.StringVar() for nombre in ("n", "m", "ct", "maxM", "p", "v", "ce")}
        self.origen = tk.StringVar(value="Configuración manual")
        self.estado = tk.StringVar(value="Introduce los datos de la instancia.")

        ventana.title("MinPol | Minimización de la polarización")
        ventana.geometry("1160x680")
        ventana.minsize(960, 630)
        ventana.configure(background=FONDO)
        self.estilos()

        barra = tk.Frame(ventana, background="#142b40", padx=24, pady=12)
        barra.pack(fill="x")
        tk.Label(barra, text="MinPol", background="#142b40", foreground=BLANCO,
                 font=("Segoe UI", 22, "bold")).pack(side="left")
        tk.Label(barra, text="Minimización de la polarización", background="#142b40",
                 foreground="#c4d6e5", font=("Segoe UI", 11)).pack(side="left", padx=14)

        principal = ttk.Frame(ventana, padding=(18, 16, 18, 8))
        principal.pack(fill="both", expand=True)
        principal.columnconfigure(0, weight=2, uniform="panel")
        principal.columnconfigure(1, weight=3, uniform="panel")
        principal.rowconfigure(0, weight=1)
        entrada = ttk.Frame(principal, padding=14, style="Panel.TFrame")
        entrada.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.crear_entrada(entrada)
        self.resultados = Resultados(principal)
        self.resultados.grid(row=0, column=1, sticky="nsew")

        pie = ttk.Frame(ventana, padding=(20, 2, 20, 10))
        pie.pack(side="bottom", fill="x", before=principal)
        self.progreso = ttk.Progressbar(pie, mode="indeterminate", length=100)
        self.etiqueta_estado = ttk.Label(pie, textvariable=self.estado, style="Estado.TLabel")
        self.etiqueta_estado.pack(side="left", fill="x", expand=True)

        for campo in self.campos.values():
            campo.trace_add("write", lambda *_: self.edicion())
        self.matriz.bind("<<Modified>>", self.cambio_matriz)
        if EJEMPLO.is_file():
            self.cargar(EJEMPLO)

    def estilos(self):
        estilo = ttk.Style(self.ventana)
        estilo.theme_use("clam")
        estilo.configure(".", font=("Segoe UI", 10), foreground=TEXTO, background=FONDO)
        estilo.configure("Panel.TFrame", background=BLANCO)
        estilo.configure("Tarjeta.TFrame", background="#eaf2f8")
        estilo.configure("Titulo.TLabel", background=BLANCO, font=("Segoe UI", 15, "bold"))
        estilo.configure("Campo.TLabel", background=BLANCO, font=("Segoe UI", 9, "bold"))
        estilo.configure("Nota.TLabel", background=BLANCO, foreground=SUAVE, font=("Segoe UI", 9))
        estilo.configure("Metrica.TLabel", background="#eaf2f8", foreground=SUAVE, font=("Segoe UI", 9))
        estilo.configure("Valor.TLabel", background="#eaf2f8", font=("Segoe UI", 14, "bold"))
        estilo.configure("VacioTitulo.TLabel", background="#eaf2f8", font=("Segoe UI", 13, "bold"))
        estilo.configure("Estado.TLabel", font=("Segoe UI", 10, "bold"))
        estilo.configure("TButton", padding=(9, 5))
        estilo.configure("Resolver.TButton", background=VERDE, foreground=BLANCO,
                         font=("Segoe UI", 11, "bold"), padding=(10, 8))
        estilo.map("Resolver.TButton", background=[("disabled", "#e2e8eb"), ("active", "#0a574c")],
                   foreground=[("disabled", SUAVE)])
        estilo.configure("TEntry", fieldbackground=BLANCO, padding=(5, 3))
        estilo.configure("TNotebook.Tab", padding=(12, 6))
        estilo.map("TNotebook.Tab", background=[("selected", BLANCO)],
                   foreground=[("selected", VERDE)])
        estilo.configure("Treeview", rowheight=27, background=BLANCO, fieldbackground=BLANCO)
        estilo.configure("Treeview.Heading", background="#eaf2f8", font=("Segoe UI", 9, "bold"))

    def crear_entrada(self, panel):
        encabezado = ttk.Frame(panel, style="Panel.TFrame")
        encabezado.pack(fill="x")
        ttk.Label(encabezado, text="Datos de entrada", style="Titulo.TLabel").pack(side="left")
        abrir = ttk.Button(encabezado, text="Abrir archivo…", command=self.abrir)
        abrir.pack(side="right")
        self.controles.append(abrir)
        ttk.Label(panel, textvariable=self.origen, style="Nota.TLabel", width=38).pack(anchor="w", pady=(2, 7))

        basicos = ttk.Frame(panel, style="Panel.TFrame")
        basicos.pack(fill="x")
        basicos.columnconfigure((0, 1), weight=1, uniform="campo")
        for i, (nombre, titulo) in enumerate((
            ("n", "Personas (n)"), ("m", "Opiniones (m)"),
            ("ct", "Presupuesto (ct)"), ("maxM", "Máx. movimientos (maxM)"),
        )):
            fila, columna = divmod(i, 2)
            marco = self.crear_campo(basicos, nombre, titulo)
            marco.grid(row=fila, column=columna, sticky="ew", padx=(0, 8) if columna == 0 else 0,
                       pady=(0, 5))

        for nombre, titulo in (("p", "Distribución inicial (p)"), ("v", "Valor de cada opinión (v)"),
                               ("ce", "Cargo por destino inicialmente vacío (ce)")):
            self.crear_campo(panel, nombre, titulo).pack(fill="x", pady=(0, 6))

        ttk.Label(panel, text="Costos por origen y destino (c)", style="Campo.TLabel").pack(anchor="w")
        ttk.Label(panel, text="Usa comas, punto decimal y una fila por origen.",
                  style="Nota.TLabel").pack(anchor="w", pady=(0, 3))
        marco = ttk.Frame(panel, style="Panel.TFrame")
        marco.pack(fill="both", expand=True)
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(0, weight=1)
        self.matriz = tk.Text(marco, width=20, height=3, wrap="none", undo=True, borderwidth=0,
                             highlightthickness=1, highlightbackground="#a5b8c8", highlightcolor=VERDE,
                             font=("Consolas", 10), foreground=TEXTO, background=BLANCO, padx=5, pady=4)
        self.matriz.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(marco, orient="vertical", command=self.matriz.yview)
        horizontal = ttk.Scrollbar(marco, orient="horizontal", command=self.matriz.xview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        self.matriz.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.controles.append(self.matriz)

        resolver_boton = ttk.Button(panel, text="Resolver", style="Resolver.TButton", command=self.resolver)
        ttk.Label(panel, text=f"Genera {ARCHIVO_DZN.relative_to(RAIZ).as_posix()}",
                  style="Nota.TLabel").pack(side="bottom", anchor="w", before=marco)
        resolver_boton.pack(side="bottom", fill="x", pady=(7, 2), before=marco)
        self.controles.append(resolver_boton)

    def crear_campo(self, padre, nombre, titulo):
        marco = ttk.Frame(padre, style="Panel.TFrame")
        ttk.Label(marco, text=titulo, style="Campo.TLabel").pack(anchor="w", pady=(0, 1))
        caja = ttk.Entry(marco, textvariable=self.campos[nombre], width=10)
        caja.pack(fill="x")
        self.controles.append(caja)
        return marco

    def abrir(self):
        ruta = filedialog.askopenfilename(parent=self.ventana, initialdir=EJEMPLO.parent,
                                         title="Abrir instancia de MinPol",
                                         filetypes=[("Instancias MinPol", "*.mpl *.dzn"),
                                                    ("MinPol (.mpl)", "*.mpl"), ("MiniZinc (.dzn)", "*.dzn")])
        if ruta:
            self.cargar(Path(ruta))

    def cargar(self, ruta):
        try:
            datos = abrir_instancia(ruta)
            valores = {"n": str(datos.n), "m": str(datos.m), "ct": decimal_exacto(datos.ct),
                       "maxM": str(datos.maxM), "p": listar(datos.p), "v": listar(datos.v, decimal_exacto),
                       "ce": listar(datos.ce, decimal_exacto)}
            matriz = "\n".join(listar(fila, decimal_exacto) for fila in datos.c)
        except (OSError, ValueError) as error:
            messagebox.showerror("No se pudo abrir la instancia", str(error), parent=self.ventana)
            return

        self.cargando = True
        for nombre, valor in valores.items():
            self.campos[nombre].set(valor)
        self.matriz.delete("1.0", "end")
        self.matriz.insert("1.0", matriz)
        self.matriz.edit_reset()
        self.matriz.edit_modified(False)
        self.cargando = False
        self.resultados.limpiar()
        self.origen.set(ruta.name)
        self.actualizar_estado("Instancia cargada · lista para resolver")

    def cambio_matriz(self, _evento):
        if self.matriz.edit_modified():
            self.matriz.edit_modified(False)
            self.edicion()

    def edicion(self):
        if not self.cargando and not self.resolviendo:
            self.resultados.limpiar()
            self.origen.set("Configuración manual")
            self.actualizar_estado("Datos editados · pulsa Resolver para calcular la solución")

    def actualizar_estado(self, texto, color=SUAVE):
        self.estado.set(texto)
        self.etiqueta_estado.configure(foreground=color)

    def resolver(self):
        if self.resolviendo:
            return
        campos = {nombre: valor.get() for nombre, valor in self.campos.items()}
        filas = self.matriz.get("1.0", "end-1c").strip("\n").split("\n")
        try:
            datos = leer_campos([campos["n"], campos["m"], campos["p"], campos["v"], campos["ce"],
                                 *filas, campos["ct"], campos["maxM"]])
        except ValueError as error:
            self.actualizar_estado("Revisa los datos de entrada", "#953c23")
            messagebox.showerror("Entrada inválida", str(error), parent=self.ventana)
            return

        self.resultados.limpiar()
        self.resolviendo = True
        for control in self.controles:
            control.configure(state="disabled")
        self.actualizar_estado(f"Ejecutando MiniZinc con HiGHS · límite de {LIMITE_SEGUNDOS} s")
        self.progreso.pack(side="right", padx=(12, 0))
        self.progreso.start()
        Thread(target=self.ejecutar, args=(datos,)).start()
        self.ventana.after(60, self.consultar)

    def ejecutar(self, datos):
        try:
            resultado = resolver(datos, self.minizinc)
        except (OSError, ValueError) as error:
            resultado = Resultado("ERROR", detalle=str(error))
        self.cola.put((datos, resultado))

    def consultar(self):
        try:
            datos, resultado = self.cola.get_nowait()
        except Empty:
            self.ventana.after(60, self.consultar)
            return
        self.progreso.stop()
        self.progreso.pack_forget()
        for control in self.controles:
            control.configure(state="normal")
        self.resolviendo = False

        mensaje = ESTADOS.get(resultado.estado, resultado.estado)
        if resultado.estado == "LIMITE":
            mensaje = ("Tiempo agotado · solución factible sin prueba de optimalidad" if resultado.solucion
                       else "Tiempo agotado · sin solución disponible")
        if resultado.solucion:
            self.resultados.mostrar(datos, resultado.solucion)
            self.actualizar_estado(mensaje + " · restricciones verificadas", VERDE)
        else:
            self.actualizar_estado(mensaje, "#953c23")
            if resultado.detalle:
                messagebox.showerror(mensaje, resultado.detalle, parent=self.ventana)


def main():
    parser = argparse.ArgumentParser(description="Interfaz gráfica de MinPol")
    parser.add_argument("--minizinc", help="Ruta al ejecutable de MiniZinc")
    args = parser.parse_args()
    ventana = tk.Tk()
    Interfaz(ventana, args.minizinc)
    ventana.mainloop()


if __name__ == "__main__":
    main()
