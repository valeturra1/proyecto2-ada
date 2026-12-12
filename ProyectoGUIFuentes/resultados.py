import tkinter as tk
from tkinter import ttk

from Pruebas.verificar import TOL, centro_y_polarizacion


FONDO = "#edf2f6"
BLANCO = "#ffffff"
TEXTO = "#172b3d"
SUAVE = "#4c6478"
VERDE = "#0c685c"
AZUL = "#375e86"


def numero(valor):
    return str(valor) if isinstance(valor, int) else f"{float(valor):.10g}"


class Resultados(ttk.Frame):
    def __init__(self, padre):
        super().__init__(padre, padding=16, style="Panel.TFrame")
        self.datos = self.solucion = None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        ttk.Label(self, text="Resultados", style="Titulo.TLabel").grid(row=0, sticky="w")

        tarjetas = ttk.Frame(self, style="Panel.TFrame")
        tarjetas.grid(row=1, sticky="ew", pady=(12, 14))
        self.indicadores = []
        for i, titulo in enumerate(("Polarización", "Presupuesto utilizado", "Movimientos ponderados")):
            tarjetas.columnconfigure(i, weight=1, uniform="indicador")
            tarjeta = ttk.Frame(tarjetas, padding=(10, 8), style="Tarjeta.TFrame")
            tarjeta.grid(row=0, column=i, sticky="nsew", padx=(0, 6 if i < 2 else 0))
            ttk.Label(tarjeta, text=titulo, style="Metrica.TLabel").pack(anchor="w")
            valor = ttk.Label(tarjeta, text="—", style="Valor.TLabel", wraplength=135)
            valor.pack(anchor="w", pady=(3, 0))
            self.indicadores.append(valor)

        self.vacio = ttk.Frame(self, style="Tarjeta.TFrame", padding=20)
        ttk.Label(self.vacio, text="Aquí verás la solución", style="VacioTitulo.TLabel").pack(expand=True,
                                                                                              anchor="s")
        ttk.Label(self.vacio, text="Configura la entrada y pulsa Resolver.", style="Metrica.TLabel").pack(
            expand=True, anchor="n", pady=(5, 0))
        self.vacio.grid(row=2, sticky="nsew")

        self.vistas = ttk.Notebook(self)
        distribucion = ttk.Frame(self.vistas, style="Panel.TFrame", padding=8)
        traslados = ttk.Frame(self.vistas, style="Panel.TFrame", padding=8)
        restricciones = ttk.Frame(self.vistas, style="Panel.TFrame", padding=8)
        self.vistas.add(distribucion, text="Distribución")
        self.vistas.add(traslados, text="Traslados")
        self.vistas.add(restricciones, text="Restricciones")

        distribucion.rowconfigure(0, weight=1)
        distribucion.columnconfigure(0, weight=1)
        self.grafica = tk.Canvas(distribucion, background=BLANCO, highlightthickness=0, yscrollincrement=30)
        barra = ttk.Scrollbar(distribucion, orient="vertical", command=self.grafica.yview)
        self.grafica.configure(yscrollcommand=barra.set)
        self.grafica.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        self.grafica.bind("<Configure>", lambda evento: self.dibujar_distribucion())
        self.grafica.bind("<MouseWheel>", self.desplazar)
        self.grafica.bind("<Button-4>", lambda evento: self.grafica.yview_scroll(-1, "units"))
        self.grafica.bind("<Button-5>", lambda evento: self.grafica.yview_scroll(1, "units"))
        self.mediana = ttk.Label(distribucion, style="Nota.TLabel")
        self.mediana.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))

        self.resumen_traslados = ttk.Label(traslados, style="Nota.TLabel")
        self.resumen_traslados.pack(anchor="w", pady=(0, 8))
        self.traslados = self.crear_tabla(traslados, (
            ("Origen", 55), ("Destino", 55), ("Personas", 64), ("Mov. ponderados", 118), ("Costo", 80)))
        self.restricciones = self.crear_tabla(restricciones, (
            ("Restricción", 180), ("Verificación", 130), ("Estado", 65)))
        self.restricciones.tag_configure("cumple", foreground=VERDE)
        ttk.Label(restricciones, text="Tolerancia numérica del presupuesto: 0.000001.",
                  style="Nota.TLabel").pack(anchor="w", pady=(6, 0))

    def crear_tabla(self, padre, columnas):
        marco = ttk.Frame(padre, style="Panel.TFrame")
        marco.pack(fill="both", expand=True)
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(0, weight=1)
        tabla = ttk.Treeview(marco, columns=[titulo for titulo, _ in columnas], show="headings")
        for titulo, ancho in columnas:
            tabla.heading(titulo, text=titulo, anchor="w")
            tabla.column(titulo, width=ancho, minwidth=ancho, anchor="w")
        tabla.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
        horizontal = ttk.Scrollbar(marco, orient="horizontal", command=tabla.xview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        tabla.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        return tabla

    def limpiar(self):
        self.datos = self.solucion = None
        for indicador in self.indicadores:
            indicador.configure(text="—")
        self.vistas.grid_remove()
        self.vacio.grid()

    def desplazar(self, evento):
        pasos = max(1, abs(evento.delta) // 120)
        self.grafica.yview_scroll(-pasos if evento.delta > 0 else pasos, "units")

    def mostrar(self, datos, solucion):
        self.datos, self.solucion = datos, solucion
        inicial = centro_y_polarizacion(datos, datos.p)[2]
        costo, movimientos = solucion["costo"], solucion["movimientos"]
        self.indicadores[0].configure(text=f"{numero(inicial)} → {numero(solucion['polarizacion'])}")
        self.indicadores[1].configure(text=f"{numero(costo)} / {numero(datos.ct)}")
        self.indicadores[2].configure(text=f"{movimientos} / {datos.maxM}")
        final = solucion["poblacion_final"]
        self.mediana.configure(text=f"Mediana final {numero(solucion['mediana_convencional'])}  ·  "
                                   f"Población {sum(datos.p)} → {sum(final)}")

        for tabla in (self.traslados, self.restricciones):
            tabla.delete(*tabla.get_children())
            tabla.yview_moveto(0)
        personas = solucion["personas_trasladadas"]
        resumen = f"Personas trasladadas: {personas}. Cada salto suma |destino − origen|."
        self.resumen_traslados.configure(text=resumen if personas else "No hubo traslados entre opiniones.")
        for k, (cantidad, costo_unitario) in enumerate(zip(solucion["x"], datos.costos)):
            i, j = divmod(k, datos.m)
            if cantidad and i != j:
                self.traslados.insert("", "end", values=(i + 1, j + 1, cantidad,
                                                         abs(i - j) * cantidad, numero(costo_unitario * cantidad)))

        filas_validas = sum(sum(solucion["x"][i * datos.m:(i + 1) * datos.m]) == cantidad
                            for i, cantidad in enumerate(datos.p))
        comprobaciones = (
            ("Conservación de población", f"{sum(final)} de {datos.n} personas", sum(final) == datos.n),
            ("Disponibilidad por origen", f"{filas_validas} de {datos.m} orígenes", filas_validas == datos.m),
            ("Presupuesto", f"{numero(costo)} / {numero(datos.ct)}", costo <= datos.ct + TOL),
            ("Límite de movimientos", f"{movimientos} / {datos.maxM}", movimientos <= datos.maxM),
        )
        for nombre, detalle, cumple in comprobaciones:
            self.restricciones.insert("", "end", values=(nombre, detalle, "Cumple" if cumple else "Incumple"),
                                      tags=("cumple",) if cumple else ())

        self.vacio.grid_remove()
        self.vistas.grid(row=2, sticky="nsew")
        self.vistas.select(0)
        self.dibujar_distribucion()
        self.grafica.yview_moveto(0)

    def dibujar_distribucion(self):
        if self.datos is None:
            return
        lienzo = self.grafica
        lienzo.delete("all")
        ancho = max(340, lienzo.winfo_width())
        columna = (ancho - 148) / 2
        inicial = self.datos.p
        final = self.solucion["poblacion_final"]
        escala = max(max(inicial), max(final))
        for texto, x in (("Opinión", 10), ("Valor", 80), ("Inicial", 145), ("Final", 145 + columna)):
            lienzo.create_text(x, 16, text=texto, anchor="w", fill=TEXTO, font=("Segoe UI", 10, "bold"))
        for i, (valor, antes, despues) in enumerate(zip(self.datos.v, inicial, final)):
            y = 33 + i * 31
            lienzo.create_rectangle(0, y, ancho, y + 31, fill=FONDO if i % 2 == 0 else BLANCO, outline="")
            lienzo.create_text(12, y + 15, text=str(i + 1), fill=TEXTO, anchor="w")
            lienzo.create_text(80, y + 15, text=f"{float(valor):.5g}", fill=TEXTO, anchor="w")
            for x, cantidad, color in ((145, antes, AZUL), (145 + columna, despues, VERDE)):
                largo = (columna - 63) * cantidad / escala
                if cantidad:
                    lienzo.create_rectangle(x, y + 10, x + max(2, largo), y + 21, fill=color, outline="")
                lienzo.create_text(x + max(0, largo) + 6, y + 15, text=str(cantidad), fill=TEXTO, anchor="w")
        lienzo.configure(scrollregion=(0, 0, ancho, 33 + 31 * self.datos.m))
