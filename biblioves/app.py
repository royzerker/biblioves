"""Interfaz de escritorio de BiblioVES (Tkinter + ttk).

Ejecutar:  python -m biblioves          (Supabase si hay .env, si no modo demo)
           python -m biblioves --demo   (fuerza datos en memoria)
"""

from __future__ import annotations

import sys
import tkinter as tk
import webbrowser
from datetime import date
from tkinter import messagebox, ttk

from . import reportes
from .biblioteca import Biblioteca
from .conexion import crear_repositorio
from .modelos import LectorMenor, Notificador, Prestamo

# Paleta institucional sobria (verde biblioteca + neutros)
VERDE = "#1f6f50"
VERDE_OSCURO = "#174f3a"
VERDE_SUAVE = "#e3f1ea"
ROJO = "#b42318"
ROJO_SUAVE = "#fdecea"
AMBAR_SUAVE = "#fff4d6"
FONDO = "#f6f7f5"
TARJETA = "#ffffff"
TEXTO = "#1d2420"
TEXTO_SUAVE = "#5b665f"
BORDE = "#d9ded9"


def fmt(d: date | None) -> str:
    return d.strftime("%d/%m/%Y") if d else "—"


class BiblioVESApp(tk.Tk):
    """Ventana principal: una pestaña por cada paso del proceso."""

    def __init__(self, biblioteca: Biblioteca):
        super().__init__()
        self.biblioteca = biblioteca
        self.title("BiblioVES · Biblioteca Municipal Mario Vargas Llosa")
        self.geometry("1100x700")
        self.minsize(960, 620)
        self.configure(bg=FONDO)
        self._fuente = "Segoe UI" if sys.platform.startswith("win") else "DejaVu Sans"
        self._estilos()
        self._cabecera()

        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.catalogo = CatalogoTab(self)
        self.prestamo = PrestamoTab(self)
        self.devolucion = DevolucionTab(self)
        self.vencidos = VencidosTab(self)
        self.lectores = LectoresTab(self)
        self.indicadores = IndicadoresTab(self)
        for tab, titulo in [
            (self.catalogo, "  Catálogo  "), (self.prestamo, "  Préstamo  "),
            (self.devolucion, "  Devolución  "), (self.vencidos, "  Vencidos  "),
            (self.lectores, "  Lectores  "), (self.indicadores, "  Indicadores  "),
        ]:
            self.pestanas.add(tab, text=titulo)
        self.pestanas.bind("<<NotebookTabChanged>>", lambda _e: self.refrescar())
        self.refrescar()

    # ------------------------------------------------------------------ estilo
    def _estilos(self) -> None:
        f = self._fuente
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=FONDO, foreground=TEXTO, font=(f, 10))
        s.configure("TFrame", background=FONDO)
        s.configure("Card.TFrame", background=TARJETA, relief="solid", borderwidth=1)
        s.configure("TLabel", background=FONDO)
        s.configure("Card.TLabel", background=TARJETA)
        s.configure("Muted.TLabel", foreground=TEXTO_SUAVE)
        s.configure("CardMuted.TLabel", background=TARJETA, foreground=TEXTO_SUAVE)
        s.configure("H2.TLabel", font=(f, 13, "bold"))
        s.configure("CardH2.TLabel", background=TARJETA, font=(f, 13, "bold"))
        s.configure("Big.TLabel", background=TARJETA, font=(f, 24, "bold"), foreground=VERDE_OSCURO)
        s.configure("TNotebook", background=FONDO, borderwidth=0)
        s.configure("TNotebook.Tab", padding=(14, 8), font=(f, 10, "bold"), background="#e8ebe8")
        s.map("TNotebook.Tab", background=[("selected", TARJETA)], foreground=[("selected", VERDE_OSCURO)])
        s.configure("Accent.TButton", background=VERDE, foreground="white", padding=(14, 8),
                    font=(f, 10, "bold"), borderwidth=0)
        s.map("Accent.TButton", background=[("active", VERDE_OSCURO), ("disabled", "#9bb8ab")])
        s.configure("TButton", padding=(12, 7))
        s.configure("TEntry", padding=6)
        s.configure("Treeview", rowheight=28, fieldbackground=TARJETA, background=TARJETA, bordercolor=BORDE)
        s.map("Treeview", background=[("selected", VERDE)], foreground=[("selected", "white")])
        s.configure("Treeview.Heading", font=(f, 10, "bold"), background="#eef1ee", padding=6)
        s.configure("TCheckbutton", background=TARJETA)

    def _cabecera(self) -> None:
        barra = tk.Frame(self, bg=VERDE, height=64)
        barra.pack(fill="x")
        tk.Label(barra, text="BiblioVES", bg=VERDE, fg="white",
                 font=(self._fuente, 18, "bold")).pack(side="left", padx=(20, 10), pady=12)
        tk.Label(barra, text="Préstamos · Biblioteca Municipal Mario Vargas Llosa · Villa El Salvador",
                 bg=VERDE, fg="#d5eadf", font=(self._fuente, 10)).pack(side="left", pady=12)
        nube = "nube" in self.biblioteca.repo.nombre
        tk.Label(barra, text=f"●  {self.biblioteca.repo.nombre}", bg=VERDE,
                 fg="#b9f6ca" if nube else "#ffe08a",
                 font=(self._fuente, 10, "bold")).pack(side="right", padx=20)
        tk.Frame(self, height=14, bg=FONDO).pack(fill="x")

    # ------------------------------------------------------------------ utilidades
    def refrescar(self) -> None:
        """Recarga la pestaña visible desde la base de datos."""
        actual = self.nametowidget(self.pestanas.select())
        try:
            actual.refrescar()
        except Exception as exc:  # error de red, credenciales, etc.
            messagebox.showerror("Error de conexión", str(exc))

    def recordar(self, prestamo: Prestamo) -> None:
        """Abre WhatsApp Web / app con el recordatorio listo para enviar."""
        try:
            webbrowser.open(Notificador.enlace_recordatorio(prestamo))
        except ValueError as exc:
            messagebox.showwarning("Recordatorio", str(exc))


# ---------------------------------------------------------------------------
# Componentes reutilizables
# ---------------------------------------------------------------------------

class Tabla(ttk.Frame):
    """Treeview con scroll y colores por estado."""

    def __init__(self, padre, columnas: list[tuple[str, str, int]], alto: int = 12):
        super().__init__(padre)
        self.tree = ttk.Treeview(self, columns=[c[0] for c in columnas], show="headings", height=alto)
        for clave, titulo, ancho in columnas:
            self.tree.heading(clave, text=titulo)
            self.tree.column(clave, width=ancho, anchor="w")
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.tag_configure("ok", background=VERDE_SUAVE)
        self.tree.tag_configure("alerta", background=ROJO_SUAVE, foreground=ROJO)
        self.tree.tag_configure("aviso", background=AMBAR_SUAVE)
        # El color de estado tapa el resaltado nativo: la fila elegida usa su propia etiqueta
        self.tree.tag_configure("elegida", background=VERDE, foreground="white")
        self.tree.bind("<<TreeviewSelect>>", self._resaltar)
        self._tags: dict[str, tuple] = {}

    def llenar(self, filas: list[tuple[tuple, str]]) -> None:
        self.tree.delete(*self.tree.get_children())
        self._tags = {}
        for i, (valores, tag) in enumerate(filas):
            self._tags[str(i)] = (tag,) if tag else ()
            self.tree.insert("", "end", iid=str(i), values=valores, tags=self._tags[str(i)])

    def _resaltar(self, _evento=None) -> None:
        elegidas = set(self.tree.selection())
        for iid, tags in self._tags.items():
            self.tree.item(iid, tags=("elegida",) if iid in elegidas else tags)

    def seleccion(self) -> int | None:
        sel = self.tree.selection()
        return int(sel[0]) if sel else None


def tarjeta(padre, titulo: str, subtitulo: str = "") -> ttk.Frame:
    marco = ttk.Frame(padre, style="Card.TFrame", padding=18)
    ttk.Label(marco, text=titulo, style="CardH2.TLabel").pack(anchor="w")
    if subtitulo:
        ttk.Label(marco, text=subtitulo, style="CardMuted.TLabel").pack(anchor="w", pady=(2, 10))
    return marco


def campo(padre, etiqueta: str, ancho: int = 30) -> ttk.Entry:
    ttk.Label(padre, text=etiqueta, style="Card.TLabel").pack(anchor="w", pady=(8, 2))
    entrada = ttk.Entry(padre, width=ancho)
    entrada.pack(anchor="w", fill="x")
    return entrada


# ---------------------------------------------------------------------------
# Pestañas
# ---------------------------------------------------------------------------

class CatalogoTab(ttk.Frame):
    """Catálogo con estado Disponible / Prestado en tiempo real y alta de libros."""

    def __init__(self, app: BiblioVESApp):
        super().__init__(app.pestanas, padding=16)
        self.app = app
        izquierda = ttk.Frame(self)
        izquierda.pack(side="left", fill="both", expand=True)

        buscador = ttk.Frame(izquierda)
        buscador.pack(fill="x", pady=(0, 10))
        ttk.Label(buscador, text="Buscar:", style="H2.TLabel").pack(side="left")
        self.busqueda = tk.StringVar()
        self.busqueda.trace_add("write", lambda *_: self.refrescar())
        ttk.Entry(buscador, textvariable=self.busqueda, width=40).pack(side="left", padx=10)
        self.contador = ttk.Label(buscador, style="Muted.TLabel")
        self.contador.pack(side="right")

        self.tabla = Tabla(izquierda, [("codigo", "Código", 70), ("titulo", "Título", 290),
                                       ("autor", "Autor", 200), ("genero", "Género", 140),
                                       ("estado", "Estado", 100)], alto=16)
        self.tabla.pack(fill="both", expand=True)

        alta = tarjeta(self, "Nuevo libro", "Agregar un ejemplar al catálogo")
        alta.pack(side="right", fill="y", padx=(16, 0))
        self.codigo = campo(alta, "Código (ej. L016)", 24)
        self.titulo = campo(alta, "Título")
        self.autor = campo(alta, "Autor")
        self.genero = campo(alta, "Género")
        ttk.Button(alta, text="Agregar libro", style="Accent.TButton",
                   command=self.agregar).pack(anchor="w", pady=(16, 0))

    def refrescar(self) -> None:
        libros = self.app.biblioteca.buscar_libros(self.busqueda.get())
        self.tabla.llenar([
            ((b.codigo, b.titulo, b.autor, b.genero,
              "Disponible" if b.esta_disponible() else "Prestado"),
             "ok" if b.esta_disponible() else "aviso")
            for b in libros
        ])
        disponibles = sum(1 for b in libros if b.esta_disponible())
        self.contador.config(text=f"{len(libros)} libros · {disponibles} disponibles")

    def agregar(self) -> None:
        try:
            libro = self.app.biblioteca.registrar_libro(self.codigo.get(), self.titulo.get(),
                                                        self.autor.get(), self.genero.get())
        except ValueError as exc:
            messagebox.showwarning("Nuevo libro", str(exc))
            return
        for e in (self.codigo, self.titulo, self.autor, self.genero):
            e.delete(0, "end")
        messagebox.showinfo("Nuevo libro", f"'{libro.titulo}' agregado al catálogo.")
        self.refrescar()


class PrestamoTab(ttk.Frame):
    """Registro de préstamo: DNI + código → valida y calcula la fecha límite."""

    def __init__(self, app: BiblioVESApp):
        super().__init__(app.pestanas, padding=16)
        self.app = app
        self.ultimo: Prestamo | None = None

        form = tarjeta(self, "Registrar préstamo",
                       "Ingrese el DNI del lector y el código del libro")
        form.pack(side="left", fill="y")
        self.dni = campo(form, "DNI del lector", 24)
        self.info_lector = ttk.Label(form, style="CardMuted.TLabel", wraplength=300)
        self.info_lector.pack(anchor="w", pady=(4, 0))
        self.codigo = campo(form, "Código del libro", 24)
        self.info_libro = ttk.Label(form, style="CardMuted.TLabel", wraplength=300)
        self.info_libro.pack(anchor="w", pady=(4, 0))
        ttk.Button(form, text="Registrar préstamo", style="Accent.TButton",
                   command=self.registrar).pack(anchor="w", pady=(18, 0))
        self.dni.bind("<KeyRelease>", lambda _e: self.ver_lector())
        self.codigo.bind("<KeyRelease>", lambda _e: self.ver_libro())

        self.resultado = tarjeta(self, "Comprobante", "El último préstamo registrado aparece aquí")
        self.resultado.pack(side="left", fill="both", expand=True, padx=(16, 0))
        self.detalle = ttk.Label(self.resultado, style="Card.TLabel", justify="left",
                                 font=(app._fuente, 11))
        self.detalle.pack(anchor="w", pady=(6, 0))
        self.limite = ttk.Label(self.resultado, style="Big.TLabel")
        self.limite.pack(anchor="w", pady=(10, 0))
        self.boton_aviso = ttk.Button(self.resultado, text="Enviar recordatorio por WhatsApp",
                                      style="Accent.TButton", state="disabled",
                                      command=lambda: self.ultimo and app.recordar(self.ultimo))
        self.boton_aviso.pack(anchor="w", pady=(18, 0))

    def ver_lector(self) -> None:
        dni = self.dni.get().strip()
        lector = self.app.biblioteca.repo.obtener_lector(dni) if len(dni) == 8 else None
        if lector:
            extra = f" · apoderado: {lector.apoderado}" if isinstance(lector, LectorMenor) else ""
            self.info_lector.config(text=f"✔ {lector.descripcion()}{extra}", foreground=VERDE)
        else:
            self.info_lector.config(text="Lector no encontrado" if len(dni) == 8 else "",
                                    foreground=ROJO)

    def ver_libro(self) -> None:
        codigo = self.codigo.get().strip()
        libro = self.app.biblioteca.repo.obtener_libro(codigo) if len(codigo) >= 4 else None
        if libro:
            ok = libro.esta_disponible()
            self.info_libro.config(text=f"{'✔' if ok else '✖'} {libro.titulo} · "
                                        f"{'Disponible' if ok else 'Prestado'}",
                                   foreground=VERDE if ok else ROJO)
        else:
            self.info_libro.config(text="")

    def registrar(self) -> None:
        try:
            p = self.app.biblioteca.registrar_prestamo(self.dni.get(), self.codigo.get())
        except ValueError as exc:
            messagebox.showwarning("Préstamo no registrado", str(exc))
            return
        self.ultimo = p
        self.detalle.config(text=(
            f"Préstamo N.° {p.id}\n"
            f"Lector: {p.lector.nombre} ({p.lector.TIPO.lower()}, {p.lector.dias_prestamo()} días)\n"
            f"Libro: {p.libro.titulo} [{p.libro.codigo}]\n"
            f"Fecha de préstamo: {fmt(p.fecha_prestamo)}"))
        self.limite.config(text=f"Devolver hasta el {fmt(p.fecha_limite)}")
        self.boton_aviso.config(state="normal")
        self.codigo.delete(0, "end")
        self.info_libro.config(text="")

    def refrescar(self) -> None:
        pass


class DevolucionTab(ttk.Frame):
    """Devolución por código; lista de préstamos activos para elegir con doble clic."""

    def __init__(self, app: BiblioVESApp):
        super().__init__(app.pestanas, padding=16)
        self.app = app
        self.activos: list[Prestamo] = []

        form = tarjeta(self, "Registrar devolución", "Código del libro que se devuelve")
        form.pack(side="left", fill="y")
        self.codigo = campo(form, "Código del libro", 24)
        ttk.Button(form, text="Registrar devolución", style="Accent.TButton",
                   command=self.devolver).pack(anchor="w", pady=(18, 0))
        self.mensaje = ttk.Label(form, style="Card.TLabel", wraplength=280, justify="left")
        self.mensaje.pack(anchor="w", pady=(16, 0))

        lista = ttk.Frame(self)
        lista.pack(side="left", fill="both", expand=True, padx=(16, 0))
        ttk.Label(lista, text="Préstamos activos (doble clic para seleccionar)",
                  style="H2.TLabel").pack(anchor="w", pady=(0, 8))
        self.tabla = Tabla(lista, [("codigo", "Código", 70), ("titulo", "Libro", 240),
                                   ("lector", "Lector", 170), ("limite", "Fecha límite", 110),
                                   ("estado", "Estado", 120)])
        self.tabla.pack(fill="both", expand=True)
        self.tabla.tree.bind("<Double-1>", self.elegir)

    def refrescar(self) -> None:
        self.activos = self.app.biblioteca.prestamos_activos()
        self.tabla.llenar([
            ((p.libro.codigo, p.libro.titulo, p.lector.nombre, fmt(p.fecha_limite),
              f"Vencido ({p.dias_retraso()} d)" if p.esta_vencido() else "Al día"),
             "alerta" if p.esta_vencido() else "")
            for p in self.activos
        ])

    def elegir(self, _evento) -> None:
        i = self.tabla.seleccion()
        if i is not None:
            self.codigo.delete(0, "end")
            self.codigo.insert(0, self.activos[i].libro.codigo)

    def devolver(self) -> None:
        try:
            p = self.app.biblioteca.registrar_devolucion(self.codigo.get())
        except ValueError as exc:
            messagebox.showwarning("Devolución", str(exc))
            return
        estado = ("a tiempo ✔" if p.devuelto_a_tiempo()
                  else f"con {p.dias_retraso()} día(s) de retraso")
        self.mensaje.config(text=f"'{p.libro.titulo}' devuelto por {p.lector.nombre} "
                                 f"el {fmt(p.fecha_devolucion)}, {estado}.\n"
                                 f"El libro vuelve a estar disponible.",
                            foreground=VERDE if p.devuelto_a_tiempo() else ROJO)
        self.codigo.delete(0, "end")
        self.refrescar()


class VencidosTab(ttk.Frame):
    """Préstamos vencidos con días de retraso y recordatorio por WhatsApp."""

    def __init__(self, app: BiblioVESApp):
        super().__init__(app.pestanas, padding=16)
        self.app = app
        self.vencidos: list[Prestamo] = []
        cabecera = ttk.Frame(self)
        cabecera.pack(fill="x", pady=(0, 8))
        self.titulo = ttk.Label(cabecera, style="H2.TLabel")
        self.titulo.pack(side="left")
        ttk.Button(cabecera, text="Enviar recordatorio al seleccionado", style="Accent.TButton",
                   command=self.recordar).pack(side="right")
        self.tabla = Tabla(self, [("lector", "Lector", 170), ("contacto", "Avisar a", 150),
                                  ("telefono", "Teléfono", 100), ("libro", "Libro", 230),
                                  ("limite", "Fecha límite", 100), ("retraso", "Días de retraso", 110)],
                           alto=16)
        self.tabla.pack(fill="both", expand=True)

    def refrescar(self) -> None:
        self.vencidos = sorted(self.app.biblioteca.listar_vencidos(),
                               key=lambda p: p.dias_retraso(), reverse=True)
        self.titulo.config(text=f"Préstamos vencidos: {len(self.vencidos)}")
        self.tabla.llenar([
            ((p.lector.nombre, p.lector.contacto_aviso(), p.lector.telefono, p.libro.titulo,
              fmt(p.fecha_limite), p.dias_retraso()), "alerta")
            for p in self.vencidos
        ])

    def recordar(self) -> None:
        i = self.tabla.seleccion()
        if i is None:
            messagebox.showinfo("Recordatorio", "Seleccione un préstamo de la lista.")
            return
        self.app.recordar(self.vencidos[i])


class LectoresTab(ttk.Frame):
    """Padrón de lectores y registro de nuevos (adulto o menor con apoderado)."""

    def __init__(self, app: BiblioVESApp):
        super().__init__(app.pestanas, padding=16)
        self.app = app
        self.tabla = Tabla(self, [("dni", "DNI", 90), ("nombre", "Nombre", 200),
                                  ("telefono", "Teléfono", 110), ("tipo", "Tipo", 80),
                                  ("plazo", "Plazo", 70), ("apoderado", "Apoderado", 170)], alto=16)
        self.tabla.pack(side="left", fill="both", expand=True)

        form = tarjeta(self, "Nuevo lector")
        form.pack(side="right", fill="y", padx=(16, 0))
        self.dni = campo(form, "DNI (8 dígitos)", 24)
        self.nombre = campo(form, "Nombres y apellidos")
        self.telefono = campo(form, "Celular (WhatsApp)", 24)
        self.menor = tk.BooleanVar()
        ttk.Checkbutton(form, text="Es menor de edad (plazo de 7 días)", variable=self.menor,
                        command=self._apoderado).pack(anchor="w", pady=(12, 0))
        self.apoderado = campo(form, "Apoderado")
        self.apoderado.config(state="disabled")
        ttk.Button(form, text="Registrar lector", style="Accent.TButton",
                   command=self.registrar).pack(anchor="w", pady=(16, 0))

    def _apoderado(self) -> None:
        self.apoderado.config(state="normal" if self.menor.get() else "disabled")

    def refrescar(self) -> None:
        self.tabla.llenar([
            ((l.dni, l.nombre, l.telefono, l.TIPO.capitalize(), f"{l.dias_prestamo()} días",
              getattr(l, "apoderado", "") or "—"), "")
            for l in self.app.biblioteca.repo.listar_lectores()
        ])

    def registrar(self) -> None:
        try:
            lector = self.app.biblioteca.registrar_lector(
                self.dni.get(), self.nombre.get(), self.telefono.get(),
                self.menor.get(), self.apoderado.get())
        except ValueError as exc:
            messagebox.showwarning("Nuevo lector", str(exc))
            return
        for e in (self.dni, self.nombre, self.telefono):
            e.delete(0, "end")
        self.apoderado.config(state="normal")
        self.apoderado.delete(0, "end")
        self.menor.set(False)
        self._apoderado()
        messagebox.showinfo("Nuevo lector", f"{lector.descripcion()} registrado.")
        self.refrescar()


class IndicadoresTab(ttk.Frame):
    """Panel de indicadores calculados con programación funcional (reportes.py)."""

    def __init__(self, app: BiblioVESApp):
        super().__init__(app.pestanas, padding=16)
        self.app = app
        self.tarjetas = ttk.Frame(self)
        self.tarjetas.pack(fill="x")
        graficos = ttk.Frame(self)
        graficos.pack(fill="both", expand=True, pady=(16, 0))
        self.top = self._lienzo(graficos, "Libros más prestados")
        self.generos = self._lienzo(graficos, "Préstamos por género")

    def _lienzo(self, padre, titulo: str) -> tk.Canvas:
        marco = ttk.Frame(padre, style="Card.TFrame", padding=14)
        marco.pack(side="left", fill="both", expand=True, padx=(0, 12))
        ttk.Label(marco, text=titulo, style="CardH2.TLabel").pack(anchor="w")
        lienzo = tk.Canvas(marco, bg=TARJETA, highlightthickness=0, height=300)
        lienzo.pack(fill="both", expand=True, pady=(8, 0))
        lienzo.bind("<Configure>", lambda _e: self.refrescar())
        return lienzo

    def refrescar(self) -> None:
        prestamos = self.app.biblioteca.repo.listar_prestamos()
        r = reportes.resumen(prestamos)
        for hijo in self.tarjetas.winfo_children():
            hijo.destroy()
        for valor, etiqueta in [
            (r["total"], "Préstamos registrados"), (r["activos"], "Préstamos activos"),
            (r["vencidos"], "Vencidos hoy"), (f"{r['a_tiempo']} %", "Devueltos a tiempo"),
            (f"{r['retraso_promedio']} d", "Retraso promedio"),
        ]:
            c = ttk.Frame(self.tarjetas, style="Card.TFrame", padding=(16, 12))
            c.pack(side="left", fill="x", expand=True, padx=(0, 10))
            ttk.Label(c, text=str(valor), style="Big.TLabel").pack(anchor="w")
            ttk.Label(c, text=etiqueta, style="CardMuted.TLabel").pack(anchor="w")
        self._barras(self.top, reportes.libros_mas_prestados(prestamos, 6))
        self._barras(self.generos, sorted(reportes.prestamos_por_genero(prestamos).items(),
                                          key=lambda kv: kv[1], reverse=True))

    def _barras(self, lienzo: tk.Canvas, datos: list[tuple[str, int]]) -> None:
        """Gráfico de barras horizontales dibujado a mano (sin librerías externas)."""
        lienzo.delete("all")
        if not datos:
            lienzo.create_text(20, 20, anchor="nw", text="Sin datos todavía", fill=TEXTO_SUAVE)
            return
        ancho = max(lienzo.winfo_width(), 300)
        maximo = max(v for _, v in datos)
        etiqueta_w, alto, sep = 200, 26, 12
        for i, (nombre, valor) in enumerate(datos):
            y = 8 + i * (alto + sep)
            texto = nombre if len(nombre) <= 28 else nombre[:27] + "…"
            lienzo.create_text(0, y + alto / 2, anchor="w", text=texto, fill=TEXTO,
                               font=(self.app._fuente, 9))
            largo = (ancho - etiqueta_w - 40) * valor / maximo
            lienzo.create_rectangle(etiqueta_w, y, etiqueta_w + largo, y + alto,
                                    fill=VERDE, width=0)
            lienzo.create_text(etiqueta_w + largo + 6, y + alto / 2, anchor="w", text=str(valor),
                               fill=TEXTO, font=(self.app._fuente, 9, "bold"))


def main() -> None:
    demo = "--demo" in sys.argv
    try:
        repo = crear_repositorio(forzar_demo=demo)
    except Exception as exc:  # credenciales inválidas o sin internet
        print(f"No se pudo conectar a Supabase ({exc}); se usa el modo demo.")
        repo = crear_repositorio(forzar_demo=True)
    BiblioVESApp(Biblioteca(repo)).mainloop()


if __name__ == "__main__":
    main()
