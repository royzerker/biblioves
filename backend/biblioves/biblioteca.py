"""Clase gestora: reglas de negocio del proceso de préstamo y devolución."""

from __future__ import annotations

from datetime import date

from . import seguridad
from .modelos import (LECTOR, Cuenta, Lector, LectorAdulto, LectorMenor, Libro, Prestamo,
                      crear_cuenta)
from .repositorio import Repositorio


class Biblioteca:
    """Orquesta el préstamo: valida, crea objetos y los persiste en el repositorio."""

    def __init__(self, repo: Repositorio):
        self.repo = repo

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

    def registrar_libro(self, codigo: str, titulo: str, autor: str = "", genero: str = "",
                        portada: str = "") -> Libro:
        if self.repo.obtener_libro(codigo.strip()):
            raise ValueError("Ya existe un libro con ese código")
        libro = Libro(codigo, titulo, autor, genero, portada=portada)
        self.repo.guardar_libro(libro)
        return libro

    def cambiar_portada(self, codigo: str, portada: str) -> Libro:
        libro = self.repo.obtener_libro(codigo.strip())
        if libro is None:
            raise ValueError("Libro no encontrado")
        portada = portada.strip()
        if portada and not portada.startswith("https://"):
            raise ValueError("La portada debe ser un enlace https://")
        libro.portada = portada
        self.repo.guardar_libro(libro)
        return libro

    def autenticar(self, usuario: str, clave: str) -> Cuenta:
        """Devuelve la cuenta si la contraseña es correcta (mismo mensaje en ambos casos)."""
        cuenta = self.repo.obtener_cuenta(usuario)
        if cuenta is None or not seguridad.verificar_clave(clave, cuenta.clave_hash):
            raise ValueError("Usuario o contraseña incorrectos")
        return cuenta

    def registrar_cuenta(self, rol: str, usuario: str, nombre: str, clave: str, dni: str = "") -> Cuenta:
        if self.repo.obtener_cuenta(usuario):
            raise ValueError("Ese usuario ya existe")
        if rol == LECTOR and self.repo.obtener_lector(dni.strip()) is None:
            raise ValueError("Primero registra al lector con ese DNI")
        cuenta = crear_cuenta(rol, usuario, nombre, seguridad.hash_clave(clave), dni if rol == LECTOR else "")
        self.repo.guardar_cuenta(cuenta)
        return cuenta
