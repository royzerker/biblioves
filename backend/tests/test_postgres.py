"""Prueba de integración contra PostgreSQL real (el contenedor Docker).

Se omite si no está definida TEST_DATABASE_URL. Para ejecutarla:

    docker compose up -d db
    TEST_DATABASE_URL=postgresql://biblioves:biblioves@localhost:5432/biblioves pytest
"""

import os
from datetime import date

import pytest

from biblioves.biblioteca import Biblioteca

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL no definida")


@pytest.fixture
def bib():
    import psycopg

    from biblioves.repositorio import PostgresRepositorio

    with psycopg.connect(URL) as con:
        con.execute("TRUNCATE prestamos, libros, lectores RESTART IDENTITY")
    return Biblioteca(PostgresRepositorio(URL))


def test_ciclo_completo_en_postgres(bib):
    bib.registrar_lector("71234567", "Diego Mendoza", "912345678", menor=True, apoderado="Luis Mendoza")
    bib.registrar_libro("L001", "El principito")
    p = bib.registrar_prestamo("71234567", "L001", date(2026, 11, 1))
    assert p.id == 1
    assert bib.repo.obtener_libro("L001").estado == "PRESTADO"
    assert [x.libro.codigo for x in bib.listar_vencidos(date(2026, 11, 30))] == ["L001"]

    bib.registrar_devolucion("L001", date(2026, 11, 30))
    assert bib.repo.obtener_libro("L001").estado == "DISPONIBLE"
    assert bib.repo.listar_prestamos()[0].dias_retraso() == 22
