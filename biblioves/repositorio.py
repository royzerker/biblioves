"""Acceso a datos: convierte filas de la base de datos en objetos del dominio.

`Repositorio` es una clase abstracta con dos implementaciones (polimorfismo):

- SupabaseRepositorio: PostgreSQL en la nube (Supabase). Es el que usa la biblioteca.
- MemoriaRepositorio:  datos en memoria, para las pruebas automáticas y el modo demo
                       cuando no hay credenciales de Supabase.

La lógica de negocio (biblioteca.py) solo conoce la interfaz, no la implementación.
"""

from __future__ import annotations

import copy
from abc import ABC, abstractmethod
from datetime import date

from .modelos import Lector, LectorMenor, Libro, Prestamo, crear_lector


class Repositorio(ABC):
    """Interfaz común de persistencia."""

    nombre = "abstracto"

    # --- Lectores ---
    @abstractmethod
    def obtener_lector(self, dni: str) -> Lector | None: ...

    @abstractmethod
    def listar_lectores(self) -> list[Lector]: ...

    @abstractmethod
    def guardar_lector(self, lector: Lector) -> None: ...

    # --- Libros ---
    @abstractmethod
    def obtener_libro(self, codigo: str) -> Libro | None: ...

    @abstractmethod
    def listar_libros(self) -> list[Libro]: ...

    @abstractmethod
    def guardar_libro(self, libro: Libro) -> None: ...

    @abstractmethod
    def actualizar_estado_libro(self, libro: Libro) -> None: ...

    # --- Préstamos ---
    @abstractmethod
    def listar_prestamos(self) -> list[Prestamo]: ...

    @abstractmethod
    def guardar_prestamo(self, prestamo: Prestamo) -> Prestamo: ...

    @abstractmethod
    def marcar_devuelto(self, prestamo: Prestamo) -> None: ...


# ---------------------------------------------------------------------------
# Conversión fila ↔ objeto (compartida por las implementaciones)
# ---------------------------------------------------------------------------

def _fecha(valor) -> date | None:
    if valor is None or isinstance(valor, date):
        return valor
    return date.fromisoformat(str(valor)[:10])


def lector_desde_fila(f: dict) -> Lector:
    return crear_lector(f["tipo"], f["dni"], f["nombre"], f.get("telefono") or "",
                        f.get("apoderado") or "")


def lector_a_fila(l: Lector) -> dict:
    return {
        "dni": l.dni,
        "nombre": l.nombre,
        "telefono": l.telefono or None,
        "tipo": l.TIPO,
        "apoderado": l.apoderado or None if isinstance(l, LectorMenor) else None,
    }


def libro_desde_fila(f: dict) -> Libro:
    return Libro(f["codigo"], f["titulo"], f.get("autor") or "", f.get("genero") or "",
                 f.get("estado") or "DISPONIBLE")


def libro_a_fila(b: Libro) -> dict:
    return {"codigo": b.codigo, "titulo": b.titulo, "autor": b.autor or None,
            "genero": b.genero or None, "estado": b.estado}


# ---------------------------------------------------------------------------
# Implementación en memoria
# ---------------------------------------------------------------------------

class MemoriaRepositorio(Repositorio):
    """Guarda todo en diccionarios. Devuelve copias, como lo haría una BD real."""

    nombre = "Memoria (modo demo)"

    def __init__(self):
        self._lectores: dict[str, dict] = {}
        self._libros: dict[str, dict] = {}
        self._prestamos: dict[int, dict] = {}
        self._siguiente_id = 1

    def obtener_lector(self, dni):
        fila = self._lectores.get(dni)
        return lector_desde_fila(fila) if fila else None

    def listar_lectores(self):
        return [lector_desde_fila(f) for f in sorted(self._lectores.values(), key=lambda f: f["nombre"])]

    def guardar_lector(self, lector):
        self._lectores[lector.dni] = lector_a_fila(lector)

    def obtener_libro(self, codigo):
        fila = self._libros.get(codigo.upper())
        return libro_desde_fila(fila) if fila else None

    def listar_libros(self):
        return [libro_desde_fila(f) for f in sorted(self._libros.values(), key=lambda f: f["titulo"])]

    def guardar_libro(self, libro):
        self._libros[libro.codigo] = libro_a_fila(libro)

    def actualizar_estado_libro(self, libro):
        self._libros[libro.codigo]["estado"] = libro.estado

    def listar_prestamos(self):
        return [
            Prestamo(
                lector_desde_fila(self._lectores[f["dni_lector"]]),
                libro_desde_fila(self._libros[f["codigo_libro"]]),
                f["fecha_prestamo"], f["fecha_limite"], f["fecha_devolucion"], f["id"],
            )
            for f in sorted(self._prestamos.values(), key=lambda f: f["id"])
        ]

    def guardar_prestamo(self, prestamo):
        prestamo.id = self._siguiente_id
        self._siguiente_id += 1
        self._prestamos[prestamo.id] = {
            "id": prestamo.id,
            "dni_lector": prestamo.lector.dni,
            "codigo_libro": prestamo.libro.codigo,
            "fecha_prestamo": prestamo.fecha_prestamo,
            "fecha_limite": prestamo.fecha_limite,
            "fecha_devolucion": prestamo.fecha_devolucion,
        }
        return prestamo

    def marcar_devuelto(self, prestamo):
        self._prestamos[prestamo.id]["fecha_devolucion"] = prestamo.fecha_devolucion

    def copia(self) -> "MemoriaRepositorio":
        return copy.deepcopy(self)


# ---------------------------------------------------------------------------
# Implementación en la nube (Supabase / PostgreSQL)
# ---------------------------------------------------------------------------

class SupabaseRepositorio(Repositorio):
    """Lee y escribe en las tablas lectores, libros y prestamos de Supabase."""

    nombre = "Supabase (nube)"

    def __init__(self, url: str, key: str):
        from supabase import create_client  # import diferido: solo si se usa la nube

        self._db = create_client(url, key)

    # Consulta de préstamos con sus relaciones (JOIN vía claves foráneas)
    _SELECT_PRESTAMOS = "*, lectores(*), libros(*)"

    def obtener_lector(self, dni):
        filas = self._db.table("lectores").select("*").eq("dni", dni).limit(1).execute().data
        return lector_desde_fila(filas[0]) if filas else None

    def listar_lectores(self):
        filas = self._db.table("lectores").select("*").order("nombre").execute().data
        return [lector_desde_fila(f) for f in filas]

    def guardar_lector(self, lector):
        self._db.table("lectores").upsert(lector_a_fila(lector)).execute()

    def obtener_libro(self, codigo):
        filas = self._db.table("libros").select("*").eq("codigo", codigo.upper()).limit(1).execute().data
        return libro_desde_fila(filas[0]) if filas else None

    def listar_libros(self):
        filas = self._db.table("libros").select("*").order("titulo").execute().data
        return [libro_desde_fila(f) for f in filas]

    def guardar_libro(self, libro):
        self._db.table("libros").upsert(libro_a_fila(libro)).execute()

    def actualizar_estado_libro(self, libro):
        self._db.table("libros").update({"estado": libro.estado}).eq("codigo", libro.codigo).execute()

    def listar_prestamos(self):
        filas = self._db.table("prestamos").select(self._SELECT_PRESTAMOS).order("id").execute().data
        return [
            Prestamo(
                lector_desde_fila(f["lectores"]),
                libro_desde_fila(f["libros"]),
                _fecha(f["fecha_prestamo"]), _fecha(f["fecha_limite"]),
                _fecha(f["fecha_devolucion"]), f["id"],
            )
            for f in filas
        ]

    def guardar_prestamo(self, prestamo):
        fila = self._db.table("prestamos").insert({
            "dni_lector": prestamo.lector.dni,
            "codigo_libro": prestamo.libro.codigo,
            "fecha_prestamo": prestamo.fecha_prestamo.isoformat(),
            "fecha_limite": prestamo.fecha_limite.isoformat(),
        }).execute().data[0]
        prestamo.id = fila["id"]
        return prestamo

    def marcar_devuelto(self, prestamo):
        self._db.table("prestamos").update(
            {"fecha_devolucion": prestamo.fecha_devolucion.isoformat()}
        ).eq("id", prestamo.id).execute()
