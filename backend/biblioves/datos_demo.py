"""Datos de ejemplo: catálogo, lectores y un historial de préstamos."""

from __future__ import annotations

from datetime import date, timedelta

from .modelos import LectorAdulto, LectorMenor, Libro, Prestamo, crear_cuenta
from .repositorio import Repositorio

LIBROS = [
    ("L001", "El principito", "Antoine de Saint-Exupéry", "Cuentos infantiles"),
    ("L002", "La ciudad y los perros", "Mario Vargas Llosa", "Novela"),
    ("L003", "Los ríos profundos", "José María Arguedas", "Novela"),
    ("L004", "Paco Yunque", "César Vallejo", "Cuentos infantiles"),
    ("L005", "Tradiciones peruanas", "Ricardo Palma", "Cuentos"),
    ("L006", "Un mundo para Julius", "Alfredo Bryce Echenique", "Novela"),
    ("L007", "Los heraldos negros", "César Vallejo", "Poesía"),
    ("L008", "Cien años de soledad", "Gabriel García Márquez", "Novela"),
    ("L009", "El caballero Carmelo", "Abraham Valdelomar", "Cuentos"),
    ("L010", "Matemática 5.° de secundaria", "Ministerio de Educación", "Texto escolar"),
    ("L011", "Historia del Perú", "Jorge Basadre", "Historia"),
    ("L012", "Harry Potter y la piedra filosofal", "J. K. Rowling", "Juvenil"),
    ("L013", "Conversación en La Catedral", "Mario Vargas Llosa", "Novela"),
    ("L014", "El zorro de arriba y el zorro de abajo", "José María Arguedas", "Novela"),
    ("L015", "Diccionario escolar", "Santillana", "Consulta"),
]

LECTORES = [
    LectorAdulto("70123456", "Carmen Quispe", "987654321"),
    LectorMenor("71234567", "Diego Mendoza", "912345678", "Luis Mendoza"),
    LectorAdulto("72345678", "Rosa Huamán", "934567812"),
    LectorMenor("73456789", "Valeria Ccori", "956781234", "Elena Ccori"),
    LectorAdulto("74567890", "Jorge Ramírez", "978123456"),
    LectorAdulto("75678901", "Lucía Torres", "923456781"),
    LectorMenor("76789012", "Mateo Salas", "945678123", "Ana Salas"),
]

# Cuentas de prueba (rol, usuario, nombre, contraseña, dni del lector)
CUENTAS = [
    ("ADMIN", "admin", "Administración BiblioVES", "admin123", ""),
    ("BIBLIOTECARIO", "bibliotecaria", "Rosa Villanueva", "biblio123", ""),
    ("LECTOR", "70123456", "Carmen Quispe", "lector123", "70123456"),
    ("LECTOR", "71234567", "Diego Mendoza", "lector123", "71234567"),
]

# (dni, código, días atrás del préstamo, días que tardó en devolver | None = sigue prestado)
HISTORIAL = [
    ("70123456", "L002", 60, 10), ("71234567", "L001", 55, 6), ("72345678", "L008", 50, 20),
    ("73456789", "L012", 45, 5), ("74567890", "L011", 44, 14), ("75678901", "L003", 40, 12),
    ("76789012", "L004", 38, 9), ("70123456", "L013", 35, 13), ("71234567", "L012", 30, 7),
    ("72345678", "L002", 28, 16), ("73456789", "L001", 25, 4), ("74567890", "L005", 24, 10),
    ("75678901", "L008", 22, 11), ("76789012", "L012", 20, 6),
    ("74567890", "L006", 20, None),
    ("76789012", "L009", 10, None),
    ("70123456", "L007", 3, None),
    ("73456789", "L004", 2, None),
    ("72345678", "L011", 1, None),
]


def cargar(repo: Repositorio, hoy: date | None = None) -> None:
    hoy = hoy or date.today()
    libros = {codigo: Libro(codigo, titulo, autor, genero) for codigo, titulo, autor, genero in LIBROS}
    for libro in libros.values():
        repo.guardar_libro(libro)
    lectores = {l.dni: l for l in LECTORES}
    for lector in lectores.values():
        repo.guardar_lector(lector)

    for dni, codigo, hace, tardo in HISTORIAL:
        inicio = hoy - timedelta(days=hace)
        devolucion = inicio + timedelta(days=tardo) if tardo is not None else None
        repo.guardar_prestamo(Prestamo(lectores[dni], libros[codigo], inicio, None, devolucion))
        libros[codigo].estado = "PRESTADO" if devolucion is None else "DISPONIBLE"
    for libro in libros.values():
        repo.actualizar_estado_libro(libro)
    cargar_cuentas(repo)


def cargar_cuentas(repo: Repositorio) -> None:
    from .seguridad import hash_clave

    for rol, usuario, nombre, clave, dni in CUENTAS:
        if repo.obtener_cuenta(usuario) is None and (not dni or repo.obtener_lector(dni)):
            repo.guardar_cuenta(crear_cuenta(rol, usuario, nombre, hash_clave(clave), dni))


if __name__ == "__main__":
    from .conexion import crear_repositorio

    repo = crear_repositorio()
    if repo.listar_libros():
        raise SystemExit("La base ya tiene libros: no se cargan los datos de ejemplo otra vez.")
    cargar(repo)
    print(f"Datos de ejemplo cargados en {repo.nombre}.")
