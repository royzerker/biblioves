"""Acceso a datos: convierte filas de la base de datos en objetos del dominio.

`Repositorio` es una clase abstracta con dos implementaciones (polimorfismo):

- PostgresRepositorio: PostgreSQL (contenedor Docker publicado en el servidor).
                       Es el que usa la biblioteca.
- MemoriaRepositorio:  datos en memoria, para las pruebas automáticas y el modo demo
                       cuando no hay DATABASE_URL configurada.

La lógica de negocio (biblioteca.py) solo conoce la interfaz, no la implementación.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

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


# ---------------------------------------------------------------------------
# Implementación en PostgreSQL (Docker)
# ---------------------------------------------------------------------------

class PostgresRepositorio(Repositorio):
    """Lee y escribe en las tablas lectores, libros y prestamos de PostgreSQL.

    Cada operación usa una conexión corta (with): si el servidor se reinicia, la
    siguiente operación vuelve a conectarse sin que la aplicación se caiga.
    """

    nombre = "PostgreSQL (Docker)"

    # Préstamos con su lector y su libro en una sola consulta (JOIN por claves foráneas)
    _SQL_PRESTAMOS = """
        SELECT p.id, p.fecha_prestamo, p.fecha_limite, p.fecha_devolucion,
               l.dni, l.nombre, l.telefono, l.tipo, l.apoderado,
               b.codigo, b.titulo, b.autor, b.genero, b.estado
        FROM prestamos p
        JOIN lectores l ON l.dni = p.dni_lector
        JOIN libros b   ON b.codigo = p.codigo_libro
        ORDER BY p.id
    """

    def __init__(self, url: str):
        import psycopg  # import diferido: el modo demo y las pruebas no lo necesitan
        from psycopg.rows import dict_row

        self._psycopg = psycopg
        self._dict_row = dict_row
        self._url = url
        with self._conectar():  # falla aquí (y no a mitad de uso) si la URL es incorrecta
            pass

    def _conectar(self):
        return self._psycopg.connect(self._url, row_factory=self._dict_row, connect_timeout=5)

    def _leer(self, sql: str, params: tuple = ()) -> list[dict]:
        with self._conectar() as con:
            return con.execute(sql, params).fetchall()

    def _escribir(self, sql: str, params: tuple = ()) -> dict | None:
        with self._conectar() as con:  # el with confirma (commit) o revierte (rollback)
            cur = con.execute(sql, params)
            return cur.fetchone() if cur.description else None

    def obtener_lector(self, dni):
        filas = self._leer("SELECT * FROM lectores WHERE dni = %s", (dni,))
        return lector_desde_fila(filas[0]) if filas else None

    def listar_lectores(self):
        return [lector_desde_fila(f) for f in self._leer("SELECT * FROM lectores ORDER BY nombre")]

    def guardar_lector(self, lector):
        f = lector_a_fila(lector)
        self._escribir(
            """INSERT INTO lectores (dni, nombre, telefono, tipo, apoderado)
               VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (dni) DO UPDATE SET nombre = EXCLUDED.nombre, telefono = EXCLUDED.telefono,
                   tipo = EXCLUDED.tipo, apoderado = EXCLUDED.apoderado""",
            (f["dni"], f["nombre"], f["telefono"], f["tipo"], f["apoderado"]),
        )

    def obtener_libro(self, codigo):
        filas = self._leer("SELECT * FROM libros WHERE codigo = %s", (codigo.strip().upper(),))
        return libro_desde_fila(filas[0]) if filas else None

    def listar_libros(self):
        return [libro_desde_fila(f) for f in self._leer("SELECT * FROM libros ORDER BY titulo")]

    def guardar_libro(self, libro):
        f = libro_a_fila(libro)
        self._escribir(
            """INSERT INTO libros (codigo, titulo, autor, genero, estado)
               VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (codigo) DO UPDATE SET titulo = EXCLUDED.titulo, autor = EXCLUDED.autor,
                   genero = EXCLUDED.genero, estado = EXCLUDED.estado""",
            (f["codigo"], f["titulo"], f["autor"], f["genero"], f["estado"]),
        )

    def actualizar_estado_libro(self, libro):
        self._escribir("UPDATE libros SET estado = %s WHERE codigo = %s", (libro.estado, libro.codigo))

    def listar_prestamos(self):
        return [
            Prestamo(lector_desde_fila(f), libro_desde_fila(f), f["fecha_prestamo"],
                     f["fecha_limite"], f["fecha_devolucion"], f["id"])
            for f in self._leer(self._SQL_PRESTAMOS)
        ]

    def guardar_prestamo(self, prestamo):
        fila = self._escribir(
            """INSERT INTO prestamos (dni_lector, codigo_libro, fecha_prestamo, fecha_limite, fecha_devolucion)
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            (prestamo.lector.dni, prestamo.libro.codigo, prestamo.fecha_prestamo,
             prestamo.fecha_limite, prestamo.fecha_devolucion),
        )
        prestamo.id = fila["id"]
        return prestamo

    def marcar_devuelto(self, prestamo):
        self._escribir("UPDATE prestamos SET fecha_devolucion = %s WHERE id = %s",
                       (prestamo.fecha_devolucion, prestamo.id))
