"""Modelo de clases de BiblioVES (Programación Orientada a Objetos).

Aquí viven las entidades del proceso de préstamo. Los cuatro pilares de la POO:

- Abstracción:     Persona y Lector son clases abstractas (ABC + @abstractmethod).
- Encapsulamiento: los datos personales (_dni, _nombre, _telefono) son protegidos
                   y se exponen solo con propiedades de lectura.
- Herencia:        Persona → Bibliotecario / Lector → LectorAdulto / LectorMenor.
- Polimorfismo:    cada tipo de lector define su plazo con dias_prestamo().
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, timedelta
from urllib.parse import quote

# Estados posibles de un libro (coinciden con el CHECK de la tabla libros)
DISPONIBLE = "DISPONIBLE"
PRESTADO = "PRESTADO"


class Persona(ABC):
    """Clase abstracta: datos comunes de toda persona del sistema."""

    def __init__(self, dni: str, nombre: str, telefono: str = ""):
        if not (len(dni) == 8 and dni.isdigit()):
            raise ValueError("El DNI debe tener 8 dígitos")
        if not nombre.strip():
            raise ValueError("El nombre es obligatorio")
        # Atributos protegidos (encapsulamiento): no se modifican desde fuera
        self._dni = dni
        self._nombre = nombre.strip()
        self._telefono = telefono.strip()

    @property
    def dni(self) -> str:
        return self._dni

    @property
    def nombre(self) -> str:
        return self._nombre

    @property
    def telefono(self) -> str:
        return self._telefono

    @abstractmethod
    def descripcion(self) -> str:
        """Cada subclase decide cómo se describe."""

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self._dni!r}, {self._nombre!r})"


class Bibliotecario(Persona):
    """Personal que registra préstamos y devoluciones."""

    def __init__(self, dni: str, nombre: str, telefono: str = "", turno: str = "Mañana"):
        super().__init__(dni, nombre, telefono)
        self.turno = turno

    def descripcion(self) -> str:
        return f"Bibliotecario(a) {self.nombre} - turno {self.turno}"


class Lector(Persona):
    """Vecino que se lleva libros. Cada subtipo define su plazo (polimorfismo)."""

    #: Valor que se guarda en la columna lectores.tipo
    TIPO = ""

    @abstractmethod
    def dias_prestamo(self) -> int:
        """Días de préstamo permitidos para este tipo de lector."""

    def contacto_aviso(self) -> str:
        """A quién se dirige el recordatorio (el menor lo recibe vía su apoderado)."""
        return self.nombre

    def descripcion(self) -> str:
        return f"{self.nombre} ({self.__class__.__name__}, {self.dias_prestamo()} días)"


class LectorAdulto(Lector):
    TIPO = "ADULTO"

    def dias_prestamo(self) -> int:
        return 14


class LectorMenor(Lector):
    TIPO = "MENOR"

    def __init__(self, dni: str, nombre: str, telefono: str = "", apoderado: str = ""):
        super().__init__(dni, nombre, telefono)
        self.apoderado = apoderado.strip()

    def dias_prestamo(self) -> int:
        return 7

    def contacto_aviso(self) -> str:
        # Polimorfismo: el aviso del menor se dirige a su apoderado
        return self.apoderado or self.nombre


def crear_lector(tipo: str, dni: str, nombre: str, telefono: str = "", apoderado: str = "") -> Lector:
    """Fábrica: crea el subtipo correcto a partir del valor guardado en la BD."""
    if tipo == LectorMenor.TIPO:
        return LectorMenor(dni, nombre, telefono, apoderado)
    if tipo == LectorAdulto.TIPO:
        return LectorAdulto(dni, nombre, telefono)
    raise ValueError(f"Tipo de lector desconocido: {tipo}")


class Libro:
    """Ejemplar del catálogo con su estado (Disponible / Prestado)."""

    def __init__(self, codigo: str, titulo: str, autor: str = "", genero: str = "",
                 estado: str = DISPONIBLE):
        if not codigo.strip() or not titulo.strip():
            raise ValueError("Código y título son obligatorios")
        self.codigo = codigo.strip().upper()
        self.titulo = titulo.strip()
        self.autor = autor.strip()
        self.genero = genero.strip()
        self.estado = estado

    def esta_disponible(self) -> bool:
        return self.estado == DISPONIBLE

    def prestar(self) -> None:
        """Valida la disponibilidad y marca el libro como prestado."""
        if not self.esta_disponible():
            raise ValueError(f"'{self.titulo}' ya está prestado")
        self.estado = PRESTADO

    def devolver(self) -> None:
        self.estado = DISPONIBLE

    def __repr__(self) -> str:
        return f"Libro({self.codigo!r}, {self.titulo!r}, {self.estado})"


class Prestamo:
    """Préstamo de un libro a un lector, con su fecha límite."""

    def __init__(self, lector: Lector, libro: Libro, fecha_prestamo: date | None = None,
                 fecha_limite: date | None = None, fecha_devolucion: date | None = None,
                 id: int | None = None):
        self.id = id
        self.lector = lector
        self.libro = libro
        self.fecha_prestamo = fecha_prestamo or date.today()
        # La fecha límite depende del tipo de lector (polimorfismo: 14 o 7 días)
        self.fecha_limite = fecha_limite or self.fecha_prestamo + timedelta(days=lector.dias_prestamo())
        self.fecha_devolucion = fecha_devolucion

    def esta_activo(self) -> bool:
        return self.fecha_devolucion is None

    def esta_vencido(self, hoy: date | None = None) -> bool:
        hoy = hoy or date.today()
        return self.esta_activo() and hoy > self.fecha_limite

    def dias_retraso(self, hoy: date | None = None) -> int:
        fin = self.fecha_devolucion or (hoy or date.today())
        return max(0, (fin - self.fecha_limite).days)

    def devuelto_a_tiempo(self) -> bool:
        return self.fecha_devolucion is not None and self.fecha_devolucion <= self.fecha_limite

    def __repr__(self) -> str:
        return f"Prestamo({self.id}, {self.lector.dni}, {self.libro.codigo}, límite {self.fecha_limite})"


class Notificador:
    """Genera el enlace de WhatsApp (wa.me) con el recordatorio de devolución."""

    @staticmethod
    def mensaje(prestamo: Prestamo) -> str:
        return (f"Hola {prestamo.lector.contacto_aviso()}, te recordamos que el libro "
                f"'{prestamo.libro.titulo}' debe devolverse el {prestamo.fecha_limite:%d/%m/%Y} "
                f"en la Biblioteca Municipal Mario Vargas Llosa. ¡Gracias!")

    @staticmethod
    def enlace_recordatorio(prestamo: Prestamo) -> str:
        telefono = "".join(c for c in prestamo.lector.telefono if c.isdigit())
        if not telefono:
            raise ValueError(f"{prestamo.lector.nombre} no tiene teléfono registrado")
        if len(telefono) == 9:  # celular peruano sin código de país
            telefono = "51" + telefono
        return f"https://wa.me/{telefono}?text={quote(Notificador.mensaje(prestamo))}"
