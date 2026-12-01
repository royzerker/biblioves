"""Clase gestora: reglas de negocio del proceso de préstamo y devolución."""

from __future__ import annotations

from datetime import date

from .modelos import Lector, LectorAdulto, LectorMenor, Libro, Prestamo
from .repositorio import Repositorio


class Biblioteca:
    """Orquesta el préstamo: valida, crea objetos y los persiste en el repositorio.

    Recibe el repositorio por inyección de dependencias, así la misma lógica funciona
    con PostgreSQL (producción) o en memoria (pruebas) sin cambiar una línea.
    """

    def __init__(self, repo: Repositorio):
        self.repo = repo

    # ------------------------------------------------------------------ préstamos
    def registrar_prestamo(self, dni: str, codigo: str, hoy: date | None = None) -> Prestamo:
        hoy = hoy or date.today()
        lector = self.repo.obtener_lector(dni.strip())
        if lector is None:
            raise ValueError("Lector no registrado")
        libro = self.repo.obtener_libro(codigo.strip())
        if libro is None:
            raise ValueError("Libro no encontrado")

        # Regla 1: no prestar si el lector tiene un préstamo vencido sin devolver
        vencidos = [p for p in self.prestamos_de(dni) if p.esta_vencido(hoy)]
        if vencidos:
            titulo = vencidos[0].libro.titulo
            raise ValueError(f"El lector tiene un préstamo vencido pendiente: '{titulo}'")

        libro.prestar()                                  # Regla 2: valida disponibilidad
        prestamo = Prestamo(lector, libro, fecha_prestamo=hoy)  # Regla 3: fecha límite 14/7 días
        self.repo.guardar_prestamo(prestamo)
        self.repo.actualizar_estado_libro(libro)
        return prestamo

    def registrar_devolucion(self, codigo: str, hoy: date | None = None) -> Prestamo:
        codigo = codigo.strip().upper()
        activo = next((p for p in self.repo.listar_prestamos()
                       if p.libro.codigo == codigo and p.esta_activo()), None)
        if activo is None:
            raise ValueError("El libro no tiene un préstamo activo")
        activo.fecha_devolucion = hoy or date.today()
        activo.libro.devolver()
        self.repo.marcar_devuelto(activo)
        self.repo.actualizar_estado_libro(activo.libro)
        return activo

    # ------------------------------------------------------------------ consultas
    def prestamos_de(self, dni: str) -> list[Prestamo]:
        return [p for p in self.repo.listar_prestamos() if p.lector.dni == dni]

    def prestamos_activos(self) -> list[Prestamo]:
        return [p for p in self.repo.listar_prestamos() if p.esta_activo()]

    def listar_vencidos(self, hoy: date | None = None) -> list[Prestamo]:
        return [p for p in self.repo.listar_prestamos() if p.esta_vencido(hoy)]

    def buscar_libros(self, texto: str = "") -> list[Libro]:
        texto = texto.strip().lower()
        libros = self.repo.listar_libros()
        if not texto:
            return libros
        return [b for b in libros
                if texto in b.titulo.lower() or texto in b.autor.lower()
                or texto in b.codigo.lower() or texto in b.genero.lower()]

    # ------------------------------------------------------------------ altas
    def registrar_lector(self, dni: str, nombre: str, telefono: str = "",
                         menor: bool = False, apoderado: str = "") -> Lector:
        if self.repo.obtener_lector(dni.strip()):
            raise ValueError("Ya existe un lector con ese DNI")
        if menor and not apoderado.strip():
            raise ValueError("Un lector menor de edad necesita apoderado")
        lector = (LectorMenor(dni.strip(), nombre, telefono, apoderado) if menor
                  else LectorAdulto(dni.strip(), nombre, telefono))
        self.repo.guardar_lector(lector)
        return lector

    def registrar_libro(self, codigo: str, titulo: str, autor: str = "", genero: str = "") -> Libro:
        if self.repo.obtener_libro(codigo.strip()):
            raise ValueError("Ya existe un libro con ese código")
        libro = Libro(codigo, titulo, autor, genero)
        self.repo.guardar_libro(libro)
        return libro
