"""Esquemas de entrada y salida de la API (Pydantic)."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from .modelos import Cuenta, Lector, LectorMenor, Libro, Notificador, Prestamo


class LibroNuevo(BaseModel):
    codigo: str = Field(min_length=1, max_length=10, examples=["L016"])
    titulo: str = Field(min_length=1, max_length=150)
    autor: str = ""
    genero: str = ""
    portada: str = Field(default="", max_length=300, description="URL; vacía = se busca en Open Library")


class CambioPortada(BaseModel):
    portada: str = Field(default="", max_length=300, description="Vacía = se busca otra vez en Open Library")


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


class Credenciales(BaseModel):
    usuario: str = Field(min_length=1, max_length=30)
    clave: str = Field(min_length=1, max_length=200)


class CuentaNueva(BaseModel):
    rol: Literal["ADMIN", "BIBLIOTECARIO", "LECTOR"]
    usuario: str = Field(min_length=3, max_length=30)
    nombre: str = Field(min_length=1, max_length=100)
    clave: str = Field(min_length=6, max_length=200)
    dni: str = ""


class CuentaSalida(BaseModel):
    usuario: str
    nombre: str
    rol: str
    dni: str

    @classmethod
    def desde(cls, c: Cuenta) -> "CuentaSalida":
        return cls(usuario=c.usuario, nombre=c.nombre, rol=c.ROL, dni=c.dni)


class Sesion(BaseModel):
    token: str
    cuenta: CuentaSalida


class Destacado(BaseModel):
    titulo: str
    veces: int


class LibroSalida(BaseModel):
    codigo: str
    titulo: str
    autor: str
    genero: str
    estado: str
    portada: str

    @classmethod
    def desde(cls, libro: Libro) -> "LibroSalida":
        return cls(codigo=libro.codigo, titulo=libro.titulo, autor=libro.autor,
                   genero=libro.genero, estado=libro.estado, portada=libro.portada)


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
        except ValueError:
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
