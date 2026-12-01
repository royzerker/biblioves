"""Actualiza el informe (.docx) con la versión de escritorio, la arquitectura, el código
renderizado, las capturas y las pruebas.

Uso:  python scripts/actualizar_informe.py ENTRADA.docx SALIDA.docx

Los párrafos nuevos se clonan de párrafos existentes del mismo informe (títulos,
viñetas, leyendas de figura APA), así heredan exactamente su formato.
"""

from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.shared import Inches
from docx.text.paragraph import Paragraph

RAIZ = Path(__file__).resolve().parent.parent
IMG = RAIZ / "docs" / "img"
CAP = RAIZ / "docs" / "capturas"
REPO_URL = "https://github.com/royzerker/biblioves"


class Informe:
    def __init__(self, ruta: str):
        self.doc = Document(ruta)
        p = self.buscar
        # Plantillas de formato tomadas del propio documento
        self.t_h1 = copy.deepcopy(p("7. Código fuente")._p)
        self.t_h2 = copy.deepcopy(p("9.1. Conclusiones")._p)
        self.t_normal = copy.deepcopy(p("La base de datos se implementó en Supabase")._p)
        self.t_bullet = copy.deepcopy(p("La programación funcional resultó adecuada")._p)
        self.t_fig_num = copy.deepcopy(p("Figura 1")._p)
        self.t_fig_titulo = copy.deepcopy(p("Diagrama de flujo del proceso de préstamo")._p)
        self.t_fig_img = copy.deepcopy(self._siguiente(p("Diagrama de flujo del proceso de préstamo")._p))
        self.t_nota = copy.deepcopy(p("Nota. Elaboración propia.")._p)
        self.t_placeholder = copy.deepcopy(p("[ Insertar captura: Catálogo")._p)

    # ------------------------------------------------------------------ búsqueda
    def buscar(self, inicio: str) -> Paragraph:
        for par in self.doc.paragraphs:
            if par.text.strip().startswith(inicio):
                return par
        raise KeyError(f"No encontrado: {inicio!r}")

    @staticmethod
    def _siguiente(el):
        return el.getnext()

    # ------------------------------------------------------------------ creación
    def _clonar(self, plantilla, texto: str | None):
        el = copy.deepcopy(plantilla)
        par = Paragraph(el, self.doc._body)
        if texto is not None:
            self._poner_texto(par, texto)
        return el

    @staticmethod
    def _poner_texto(par: Paragraph, texto: str) -> None:
        """Reemplaza el texto conservando el formato del primer run."""
        runs = par.runs
        if not runs:
            par.add_run(texto)
            return
        runs[0].text = texto
        for r in runs[1:]:
            r._r.getparent().remove(r._r)

    def _imagen(self, ruta: Path, ancho: float):
        el = copy.deepcopy(self.t_fig_img)
        for r in el.findall(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}r"):
            el.remove(r)
        par = Paragraph(el, self.doc._body)
        par.add_run().add_picture(str(ruta), width=Inches(ancho))
        return el

    def h1(self, texto): return self._clonar(self.t_h1, texto)
    def h2(self, texto): return self._clonar(self.t_h2, texto)
    def parrafo(self, texto): return self._clonar(self.t_normal, texto)
    def vineta(self, texto): return self._clonar(self.t_bullet, texto)

    def nota(self, texto="Elaboración propia."):
        el = copy.deepcopy(self.t_nota)
        runs = Paragraph(el, self.doc._body).runs
        runs[1].text = texto
        return el

    def figura(self, titulo: str, ruta: Path, ancho: float = 6.0, nota: str = "Elaboración propia."):
        return [self._clonar(self.t_fig_num, "Figura 0"), self._clonar(self.t_fig_titulo, titulo),
                self._imagen(ruta, ancho), self.nota(nota)]

    def pendiente(self, titulo: str, texto: str):
        """Figura que el equipo debe completar (resaltada en amarillo)."""
        hueco = self._clonar(self.t_placeholder, texto)
        for r in Paragraph(hueco, self.doc._body).runs:
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        return [self._clonar(self.t_fig_num, "Figura 0"), self._clonar(self.t_fig_titulo, titulo), hueco]

    # ------------------------------------------------------------------ inserción
    @staticmethod
    def despues(ancla, elementos) -> None:
        ancla = getattr(ancla, "_p", ancla)
        for el in elementos:
            ancla.addnext(el)
            ancla = el

    @staticmethod
    def quitar(*elementos) -> None:
        for el in elementos:
            el = getattr(el, "_p", getattr(el, "_tbl", el))
            el.getparent().remove(el)

    def renombrar(self, inicio: str, nuevo: str) -> None:
        self._poner_texto(self.buscar(inicio), nuevo)

    def reemplazar_en(self, inicio: str, viejo: str, nuevo: str) -> None:
        par = self.buscar(inicio)
        for r in par.runs:
            if viejo in r.text:
                r.text = r.text.replace(viejo, nuevo)
                return
        raise KeyError(f"{viejo!r} no está en un solo run de {inicio!r}")

    # ------------------------------------------------------------------ tablas
    @staticmethod
    def celda(cell, texto: str) -> None:
        Informe._poner_texto(cell.paragraphs[0], texto)

    def fila(self, tabla, valores) -> None:
        nueva = copy.deepcopy(tabla.rows[-1]._tr)
        tabla._tbl.append(nueva)
        for cell, v in zip(tabla.rows[-1].cells, valores):
            self.celda(cell, v)

    def numerar_figuras(self) -> int:
        """Numera las figuras en orden y mantiene juntos número, título e imagen."""
        n = 0
        for par in self.doc.paragraphs:
            if re.fullmatch(r"Figura \d+", par.text.strip()):
                n += 1
                self._poner_texto(par, f"Figura {n}")
                # Número → título → imagen en la misma página (APA)
                titulo = Paragraph(par._p.getnext(), self.doc._body)
                imagen = Paragraph(titulo._p.getnext(), self.doc._body)
                for p in (par, titulo, imagen):
                    p.paragraph_format.keep_with_next = True
        return n


def actualizar(entrada: str, salida: str) -> None:
    inf = Informe(entrada)
    doc = inf.doc
    tablas = doc.tables

    # --- 3. Objetivo general: solución de escritorio (lineamientos)
    inf.reemplazar_en("Desarrollar el sistema BiblioVES", "Desarrollar el sistema ",
                      "Desarrollar el sistema de escritorio ")

    # --- 5.1 Tabla de clases: al día con el código
    clases = tablas[2]
    for fila in clases.rows:
        nombre = fila.cells[0].text.strip()
        if nombre == "Lector (abstracta)":
            inf.celda(fila.cells[1], "Hereda de Persona; TIPO")
            inf.celda(fila.cells[2], "dias_prestamo(), contacto_aviso(), descripcion()")
        elif nombre == "LectorMenor":
            inf.celda(fila.cells[2], "dias_prestamo() → 7, contacto_aviso() → apoderado")
        elif nombre == "Biblioteca":
            inf.celda(fila.cells[1], "repo: Repositorio")
            inf.celda(fila.cells[2], "registrar_prestamo(), registrar_devolucion(), listar_vencidos(), "
                                     "registrar_lector(), registrar_libro()")
        elif nombre == "Notificador":
            inf.celda(fila.cells[2], "mensaje(), enlace_recordatorio()")
    inf.fila(clases, ["Repositorio (abstracta)", "—",
                      "obtener_lector(), obtener_libro(), listar_prestamos(), guardar_prestamo(), "
                      "marcar_devuelto(), actualizar_estado_libro()"])
    inf.fila(clases, ["SupabaseRepositorio / MemoriaRepositorio", "Heredan de Repositorio",
                      "Implementan la interfaz en la nube (Supabase) y en memoria (pruebas y modo demo)"])

    # --- 5.3 UML actualizado (incluye Repositorio y sus implementaciones)
    titulo_uml = inf.buscar("Diagrama de clases UML de BiblioVES")
    img_uml = titulo_uml._p.getnext()
    inf.despues(titulo_uml, [inf._imagen(IMG / "fig_uml.png", 6.2), inf.nota()])
    inf.quitar(img_uml)

    # --- 6. Modelo físico: ER, script renderizado, restricciones y evidencia en la nube
    titulo_er = inf.buscar("Modelo físico de la base de datos")
    img_er = titulo_er._p.getnext()
    inf.despues(titulo_er, [inf._imagen(IMG / "fig_er.png", 5.8)])
    inf.quitar(img_er)

    etiqueta_sql = inf.buscar("Script de creación (schema.sql)")
    tabla_sql = tablas[3]
    inf.despues(etiqueta_sql, [
        inf.parrafo("Además de las tablas, el script refuerza las reglas de negocio en la propia base de "
                    "datos: un índice único parcial impide que un libro tenga dos préstamos activos, las "
                    "restricciones CHECK validan el DNI, el tipo de lector, el apoderado obligatorio del menor "
                    "y la coherencia de las fechas, y la seguridad a nivel de filas (RLS) evita que los datos "
                    "de los lectores se lean con la clave pública."),
        *inf.figura("Script de creación de la base de datos (schema.sql)", IMG / "code_schema.png"),
        inf.parrafo("El script se ejecuta en Supabase → SQL Editor. La aplicación se conecta con la URL del "
                    "proyecto y la clave secreta guardadas en el archivo .env de la PC de la biblioteca, que "
                    "nunca se publica."),
        *inf.pendiente("Tablas lectores, libros y prestamos en el Table Editor de Supabase",
                       "[ Insertar captura: Supabase → Table Editor mostrando las tablas con datos ]"),
    ])
    inf.quitar(etiqueta_sql, tabla_sql)

    # --- 7. Arquitectura de la solución (nueva sección, lineamiento 12)
    h_codigo = inf.buscar("7. Código fuente")
    inf.despues(h_codigo._p.getprevious(), [
        inf.h1("7. Arquitectura de la solución"),
        inf.parrafo("BiblioVES es una aplicación de escritorio para Windows desarrollada en Python con la "
                    "librería estándar Tkinter, tal como exigen los lineamientos del proyecto. Se organiza en "
                    "capas: cada una tiene una responsabilidad y solo se comunica con la capa inferior. Los "
                    "datos se guardan en Supabase (PostgreSQL en la nube) a través de su API REST por HTTPS."),
        *inf.figura("Arquitectura en capas de BiblioVES", IMG / "fig_arquitectura.png", 6.2),
        inf.h2("7.1. Capas del sistema"),
        inf.vineta("Presentación (app.py): ventanas, formularios, tablas y gráficos con Tkinter/ttk. No contiene "
                   "reglas de negocio; solo llama a la clase Biblioteca."),
        inf.vineta("Negocio (biblioteca.py y reportes.py): valida y registra préstamos y devoluciones, y calcula "
                   "los indicadores con programación funcional."),
        inf.vineta("Dominio (modelos.py): las clases del problema, donde se aplican los cuatro pilares de la POO."),
        inf.vineta("Datos (repositorio.py): convierte filas de la base de datos en objetos y viceversa."),
        inf.h2("7.2. Decisiones de diseño"),
        inf.vineta("Inyección de dependencias: Biblioteca recibe el repositorio en su constructor, por lo que la "
                   "misma lógica funciona con Supabase en producción y en memoria durante las pruebas."),
        inf.vineta("Polimorfismo en la capa de datos: SupabaseRepositorio y MemoriaRepositorio implementan la misma "
                   "clase abstracta Repositorio y son intercambiables."),
        inf.vineta("Defensa en profundidad: las reglas se validan en Python y también en la base de datos "
                   "(restricciones CHECK e índice único parcial)."),
        inf.vineta("Modo demostración: si no hay credenciales de Supabase, la aplicación arranca con datos de "
                   "ejemplo en memoria, lo que permite exponer el sistema sin conexión a internet."),
    ])

    # --- 8. Código fuente (antes 7)
    inf.renombrar("7. Código fuente", "8. Código fuente")
    inf.renombrar("El sistema está organizado en cinco módulos",
                  "El sistema está organizado en el paquete biblioves, con un módulo por responsabilidad:")
    modulos = tablas[4]
    for fila in modulos.rows:
        archivo = fila.cells[0].text.strip()
        if archivo == "app.py":
            inf.celda(fila.cells[1], "Interfaz de escritorio con Tkinter: pestañas Catálogo, Préstamo, "
                                     "Devolución, Vencidos, Lectores e Indicadores")
        elif archivo == "repositorio.py":
            inf.celda(fila.cells[1], "Repositorio abstracto y sus implementaciones: Supabase (nube) y memoria; "
                                     "convierte filas en objetos")
    inf.fila(modulos, ["conexion.py", "Lee el archivo .env y elige Supabase o el modo demostración"])
    inf.fila(modulos, ["datos_demo.py", "Catálogo, lectores e historial de préstamos de ejemplo"])

    etiquetas = ["modelos.py (herencia", "biblioteca.py (reglas", "reportes.py (programación"]
    viejos = [inf.buscar(e) for e in etiquetas]
    tablas_codigo = [tablas[5], tablas[6], tablas[7]]
    inf.despues(tablas_codigo[-1]._tbl, [
        inf.parrafo("A continuación se muestran los módulos principales. El resaltado de sintaxis y la "
                    "numeración de líneas corresponden a los archivos del repositorio."),
        *inf.figura("modelos.py: abstracción y encapsulamiento", IMG / "code_modelos_1.png",
                    nota="Código fuente del proyecto."),
        *inf.figura("modelos.py: herencia y polimorfismo", IMG / "code_modelos_2.png",
                    nota="Código fuente del proyecto."),
        *inf.figura("modelos.py: Prestamo y Notificador", IMG / "code_modelos_3.png",
                    nota="Código fuente del proyecto."),
        *inf.figura("repositorio.py: interfaz abstracta de persistencia", IMG / "code_repositorio.png",
                    nota="Código fuente del proyecto."),
        *inf.figura("repositorio.py: implementación en Supabase", IMG / "code_supabase.png",
                    nota="Código fuente del proyecto."),
        *inf.figura("biblioteca.py: reglas de negocio del préstamo y la devolución", IMG / "code_biblioteca.png",
                    nota="Código fuente del proyecto."),
        *inf.figura("reportes.py: indicadores con programación funcional", IMG / "code_reportes.png",
                    nota="Código fuente del proyecto."),
        *inf.figura("app.py: la interfaz delega en la capa de negocio", IMG / "code_app.png",
                    nota="Código fuente del proyecto."),
    ])
    inf.quitar(*viejos, *(t._tbl for t in tablas_codigo))
    inf.renombrar("El código completo, incluyendo",
                  f"El código completo, las pruebas y las instrucciones de instalación están publicados en "
                  f"{REPO_URL}. Para ejecutarlo en Windows: pip install -r requirements.txt y luego "
                  f"python -m biblioves (con la opción --demo funciona sin conexión).")

    # --- 9. Presentación de la automatización (antes 8): capturas reales
    inf.renombrar("8. Presentación de la automatización", "9. Presentación de la automatización")
    inf.renombrar("A continuación se muestra la evidencia",
                  "A continuación se muestra la aplicación de escritorio en funcionamiento en Windows, "
                  "recorriendo el proceso de préstamo de principio a fin:")
    nota_app = "Captura de la aplicación BiblioVES en Windows."
    capturas = {
        "[ Insertar captura: Catálogo": inf.figura(
            "Catálogo con el estado Disponible / Prestado y búsqueda en tiempo real",
            CAP / "01_catalogo.png", nota=nota_app),
        "[ Insertar captura: Registro de préstamo": inf.figura(
            "Registro de préstamo: el lector menor recibe 7 días y la fecha límite se calcula sola",
            CAP / "02_prestamo.png", nota=nota_app),
        "[ Insertar captura: Mensaje de recordatorio": inf.figura(
            "Recordatorio generado por BiblioVES abierto en WhatsApp, dirigido al apoderado del menor",
            IMG / "fig_whatsapp.png", 5.6, nota="Enlace wa.me generado por la clase Notificador."),
        "[ Insertar captura: Registro de devolución": inf.figura(
            "Registro de devolución y lista de préstamos activos", CAP / "03_devolucion.png", nota=nota_app),
        "[ Insertar captura: Lista de préstamos vencidos": inf.figura(
            "Préstamos vencidos con días de retraso y recordatorio", CAP / "04_vencidos.png", nota=nota_app)
            + inf.figura("Padrón de lectores y registro de lectores adultos y menores",
                         CAP / "05_lectores.png", nota=nota_app),
        "[ Insertar captura: Panel de indicadores": inf.figura(
            "Panel de indicadores calculados con programación funcional", CAP / "06_indicadores.png",
            nota=nota_app),
    }
    for inicio, elementos in capturas.items():
        hueco = inf.buscar(inicio)
        inf.despues(hueco, elementos)
        inf.quitar(hueco)

    h_conclusiones = inf.buscar("9. Conclusiones y recomendaciones")
    inf.despues(h_conclusiones._p.getprevious(), [
        inf.h2("9.1. Pruebas del software"),
        inf.parrafo("Las reglas de negocio se verificaron con 23 pruebas automáticas escritas con pytest. Usan el "
                    "repositorio en memoria, por lo que se ejecutan en menos de un segundo y sin internet:"),
        inf.vineta("Modelo (POO): no se pueden instanciar las clases abstractas, el DNI es de solo lectura, la "
                   "herencia es correcta y el plazo es de 14 o 7 días según el tipo de lector."),
        inf.vineta("Reglas de negocio: no se presta un libro ocupado, se bloquea al lector con un préstamo vencido, "
                   "la devolución libera el libro y la lista de vencidos es correcta."),
        inf.vineta("Recordatorio: el enlace de WhatsApp lleva el número con código de país y se dirige al "
                   "apoderado cuando el lector es menor."),
        inf.vineta("Indicadores (funcional): resultados correctos y sin modificar la lista original (funciones "
                   "puras)."),
        *inf.figura("Ejecución de las 23 pruebas automáticas (todas aprobadas)", IMG / "fig_pytest.png",
                    nota="Salida de python -m pytest -v."),
    ])

    # --- 10. Conclusiones (antes 9)
    inf.renombrar("9. Conclusiones y recomendaciones", "10. Conclusiones y recomendaciones")
    inf.renombrar("9.1. Conclusiones", "10.1. Conclusiones")
    inf.renombrar("9.2. Recomendaciones", "10.2. Recomendaciones y mejoras futuras")
    inf.despues(inf.buscar("BiblioVES reemplaza el cuaderno"), [
        inf.vineta("La arquitectura en capas con un repositorio abstracto permitió probar las reglas de negocio "
                   "con 23 pruebas automáticas sin depender de internet y cambiar entre la nube y el modo "
                   "demostración sin modificar el código."),
    ])

    # --- Referencias
    inf.renombrar("Streamlit. (2026)",
                  "Python Software Foundation. (2026). tkinter — Python interface to Tcl/Tk. "
                  "https://docs.python.org/3/library/tkinter.html")
    ref = inf.buscar("Python Software Foundation. (2026). tkinter")
    inf.despues(ref, [
        inf._clonar(ref._p, "pytest. (2026). pytest documentation. https://docs.pytest.org"),
        inf._clonar(ref._p, f"Cerdan Diaz, R. (2026). BiblioVES [Código fuente]. GitHub. {REPO_URL}"),
    ])

    total = inf.numerar_figuras()
    doc.save(salida)
    print(f"Informe guardado en {salida} ({total} figuras)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    actualizar(sys.argv[1], sys.argv[2])
