"""Acceso a datos: convierte filas de la base de datos en objetos del dominio."""

from __future__ import annotations

from abc import ABC, abstractmethod

from .modelos import Cuenta, Lector, LectorMenor, Libro, Prestamo, crear_cuenta, crear_lector


class Repositorio(ABC):

    nombre = "abstracto"

    @abstractmethod
    def obtener_lector(self, dni: str) -> Lector | None: ...

    @abstractmethod
    def listar_lectores(self) -> list[Lector]: ...

    @abstractmethod
    def guardar_lector(self, lector: Lector) -> None: ...

    @abstractmethod
    def obtener_libro(self, codigo: str) -> Libro | None: ...

    @abstractmethod
    def listar_libros(self) -> list[Libro]: ...

    @abstractmethod
    def guardar_libro(self, libro: Libro) -> None: ...

    @abstractmethod
    def actualizar_estado_libro(self, libro: Libro) -> None: ...

    @abstractmethod
    def listar_prestamos(self) -> list[Prestamo]: ...

    @abstractmethod
    def guardar_prestamo(self, prestamo: Prestamo) -> Prestamo: ...

    @abstractmethod
    def marcar_devuelto(self, prestamo: Prestamo) -> None: ...

    @abstractmethod
    def obtener_cuenta(self, usuario: str) -> Cuenta | None: ...

    @abstractmethod
    def listar_cuentas(self) -> list[Cuenta]: ...

    @abstractmethod
    def guardar_cuenta(self, cuenta: Cuenta) -> None: ...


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
                 f.get("estado") or "DISPONIBLE", f.get("portada") or "")


def cuenta_desde_fila(f: dict) -> Cuenta:
    return crear_cuenta(f["rol"], f["usuario"], f["nombre"], f["clave_hash"], f.get("dni_lector") or "")


def cuenta_a_fila(c: Cuenta) -> dict:
    return {"usuario": c.usuario, "nombre": c.nombre, "rol": c.ROL, "clave_hash": c.clave_hash,
            "dni_lector": c.dni or None}


def libro_a_fila(b: Libro) -> dict:
    return {"codigo": b.codigo, "titulo": b.titulo, "autor": b.autor or None,
            "genero": b.genero or None, "estado": b.estado,
            "portada": b.portada or None}


class MemoriaRepositorio(Repositorio):
    """Guarda todo en diccionarios. Devuelve copias, como lo haría una BD real."""

    nombre = "Memoria (modo demo)"

    def __init__(self):
        self._lectores: dict[str, dict] = {}
        self._libros: dict[str, dict] = {}
        self._prestamos: dict[int, dict] = {}
        self._cuentas: dict[str, dict] = {}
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

    def obtener_cuenta(self, usuario):
        fila = self._cuentas.get(usuario.strip().lower())
        return cuenta_desde_fila(fila) if fila else None

    def listar_cuentas(self):
        return [cuenta_desde_fila(f) for f in sorted(self._cuentas.values(), key=lambda f: f["usuario"])]

    def guardar_cuenta(self, cuenta):
        self._cuentas[cuenta.usuario] = cuenta_a_fila(cuenta)


class PostgresRepositorio(Repositorio):
    """Lee y escribe en las tablas lectores, libros y prestamos de PostgreSQL."""

    nombre = "PostgreSQL"

    # Préstamos con su lector y su libro en una sola consulta (JOIN por claves foráneas)
    _SQL_PRESTAMOS = """
        SELECT p.id, p.fecha_prestamo, p.fecha_limite, p.fecha_devolucion,
               l.dni, l.nombre, l.telefono, l.tipo, l.apoderado,
               b.codigo, b.titulo, b.autor, b.genero, b.estado, b.portada
        FROM prestamos p
        JOIN lectores l ON l.dni = p.dni_lector
        JOIN libros b   ON b.codigo = p.codigo_libro
        ORDER BY p.id
    """

    def __init__(self, url: str):
        from psycopg.rows import dict_row  # import diferido: el modo demo y las pruebas no lo necesitan
        from psycopg_pool import ConnectionPool

        # Conexiones reutilizadas: con una base en la nube abrir una cuesta casi un segundo.
        self._pool = ConnectionPool(url, min_size=1, max_size=5, open=True, timeout=10,
                                    kwargs={"row_factory": dict_row, "connect_timeout": 5},
                                    max_idle=240)  # antes de que Neon suspenda la base (5 min)
        self._pool.wait(timeout=10)  # falla aquí (y no a mitad de uso) si la URL es incorrecta
        with self._conectar() as con:
            con.execute(self._SQL_CUENTAS)
            con.execute("ALTER TABLE libros ADD COLUMN IF NOT EXISTS portada VARCHAR(300)")

    # Igual que en db/schema.sql: crea la tabla en bases anteriores a las cuentas.
    _SQL_CUENTAS = """
        CREATE TABLE IF NOT EXISTS cuentas (
          usuario     VARCHAR(30)  PRIMARY KEY CHECK (usuario ~ '^[a-z0-9._-]{3,30}$'),
          nombre      VARCHAR(100) NOT NULL,
          rol         VARCHAR(15)  NOT NULL CHECK (rol IN ('ADMIN', 'BIBLIOTECARIO', 'LECTOR')),
          clave_hash  VARCHAR(200) NOT NULL,
          dni_lector  VARCHAR(8)   REFERENCES lectores(dni),
          creado_en   TIMESTAMPTZ  NOT NULL DEFAULT now(),
          CONSTRAINT lector_con_dni CHECK (rol <> 'LECTOR' OR dni_lector IS NOT NULL)
        )
    """

    def _conectar(self):
        return self._pool.connection()

    def _leer(self, sql: str, params: tuple = ()) -> list[dict]:
        with self._conectar() as con:
            return con.execute(sql, params).fetchall()

    def _escribir(self, sql: str, params: tuple = ()) -> dict | None:
        with self._conectar() as con:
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
            """INSERT INTO libros (codigo, titulo, autor, genero, estado, portada)
               VALUES (%s, %s, %s, %s, %s, %s)
               ON CONFLICT (codigo) DO UPDATE SET titulo = EXCLUDED.titulo, autor = EXCLUDED.autor,
                   genero = EXCLUDED.genero, estado = EXCLUDED.estado, portada = EXCLUDED.portada""",
            (f["codigo"], f["titulo"], f["autor"], f["genero"], f["estado"], f["portada"]),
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

    def obtener_cuenta(self, usuario):
        filas = self._leer("SELECT * FROM cuentas WHERE usuario = %s", (usuario.strip().lower(),))
        return cuenta_desde_fila(filas[0]) if filas else None

    def listar_cuentas(self):
        return [cuenta_desde_fila(f) for f in self._leer("SELECT * FROM cuentas ORDER BY rol, usuario")]

    def guardar_cuenta(self, cuenta):
        f = cuenta_a_fila(cuenta)
        self._escribir(
            """INSERT INTO cuentas (usuario, nombre, rol, clave_hash, dni_lector)
               VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (usuario) DO UPDATE SET nombre = EXCLUDED.nombre, rol = EXCLUDED.rol,
                   clave_hash = EXCLUDED.clave_hash, dni_lector = EXCLUDED.dni_lector""",
            (f["usuario"], f["nombre"], f["rol"], f["clave_hash"], f["dni_lector"]),
        )
