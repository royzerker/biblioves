"""Esquemas de entrada y salida de la API (Pydantic).

Separan el formato JSON de las clases del dominio: la API nunca expone los
atributos protegidos de los objetos, solo lo que estos esquemas declaran.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from .modelos import Lector, LectorMenor, Libro, Notificador, Prestamo


# --------------------------------------------------------------------- entrada
class LibroNuevo(BaseModel):
    codigo: str = Field(min_length=1, max_length=10, examples=["L016"])
    titulo: str = Field(min_length=1, max_length=150)
    autor: str = ""
    genero: str = ""


class LectorNuevo(BaseModel):
    dni: str = Field(pattern=r"^\d{8}$", examples=["70123456"])
    nombre: str = Field(min_length=1, max_length=100)
    telefono: str = ""
    menor: bool = False
    apoderado: str = ""


class PrestamoNuevo(BaseModel):
    dni: str = Field(pattern=r"^\d{8}$")
    codigo: str = Field(min_length=1)


class Devolucion(BaseModel):
    codigo: str = Field(min_length=1)


# ---------------------------------------------------------------------- salida
class LibroSalida(BaseModel):
    codigo: str
    titulo: str
    autor: str
    genero: str
    estado: str

    @classmethod
    def desde(cls, libro: Libro) -> "LibroSalida":
        return cls(codigo=libro.codigo, titulo=libro.titulo, autor=libro.autor,
                   genero=libro.genero, estado=libro.estado)


class LectorSalida(BaseModel):
    dni: str
    nombre: str
    telefono: str
    tipo: str
    apoderado: str
    dias_prestamo: int

    @classmethod
    def desde(cls, lector: Lector) -> "LectorSalida":
        return cls(dni=lector.dni, nombre=lector.nombre, telefono=lector.telefono,
                   tipo=lector.TIPO,
                   apoderado=lector.apoderado if isinstance(lector, LectorMenor) else "",
                   dias_prestamo=lector.dias_prestamo())


class PrestamoSalida(BaseModel):
    id: int | None
    lector: LectorSalida
    libro: LibroSalida
    fecha_prestamo: date
    fecha_limite: date
    fecha_devolucion: date | None
    activo: bool
    vencido: bool
    dias_retraso: int
    whatsapp: str | None = Field(description="Enlace wa.me con el recordatorio (si hay teléfono)")

    @classmethod
    def desde(cls, p: Prestamo, hoy: date | None = None) -> "PrestamoSalida":
        try:
            enlace = Notificador.enlace_recordatorio(p) if p.esta_activo() else None
        except ValueError:  # lector sin teléfono
            enlace = None
        return cls(id=p.id, lector=LectorSalida.desde(p.lector), libro=LibroSalida.desde(p.libro),
                   fecha_prestamo=p.fecha_prestamo, fecha_limite=p.fecha_limite,
                   fecha_devolucion=p.fecha_devolucion, activo=p.esta_activo(),
                   vencido=p.esta_vencido(hoy), dias_retraso=p.dias_retraso(hoy), whatsapp=enlace)


class Conteo(BaseModel):
    nombre: str
    cantidad: int


class Indicadores(BaseModel):
    total: int
    activos: int
    vencidos: int
    a_tiempo: float
    retraso_promedio: float
    mas_prestados: list[Conteo]
    por_genero: list[Conteo]
    por_tipo_lector: list[Conteo]


class Estado(BaseModel):
    repositorio: str
    base_de_datos: bool
    libros: int
    lectores: int
