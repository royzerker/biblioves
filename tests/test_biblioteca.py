"""Pruebas de las reglas de negocio con el repositorio en memoria."""

from datetime import date, timedelta

import pytest

from biblioves import reportes
from biblioves.biblioteca import Biblioteca
from biblioves.repositorio import MemoriaRepositorio

HOY = date(2026, 11, 30)


@pytest.fixture
def bib():
    b = Biblioteca(MemoriaRepositorio())
    b.registrar_lector("70123456", "Carmen Quispe", "987654321")
    b.registrar_lector("71234567", "Diego Mendoza", "912345678", menor=True, apoderado="Luis Mendoza")
    b.registrar_libro("L001", "El principito", "Saint-Exupéry", "Cuentos infantiles")
    b.registrar_libro("L002", "La ciudad y los perros", "Mario Vargas Llosa", "Novela")
    return b


def test_prestamo_calcula_fecha_y_marca_prestado(bib):
    p = bib.registrar_prestamo("71234567", "L001", HOY)
    assert p.id == 1
    assert p.fecha_limite == HOY + timedelta(days=7)
    assert bib.repo.obtener_libro("L001").estado == "PRESTADO"


def test_no_presta_libro_ocupado(bib):
    bib.registrar_prestamo("70123456", "L001", HOY)
    with pytest.raises(ValueError, match="ya está prestado"):
        bib.registrar_prestamo("71234567", "L001", HOY)


def test_bloquea_lector_con_vencido(bib):
    bib.registrar_prestamo("71234567", "L001", HOY)
    with pytest.raises(ValueError, match="vencido"):
        bib.registrar_prestamo("71234567", "L002", HOY + timedelta(days=8))


def test_lector_y_libro_inexistentes(bib):
    with pytest.raises(ValueError, match="Lector no registrado"):
        bib.registrar_prestamo("79999999", "L001", HOY)
    with pytest.raises(ValueError, match="Libro no encontrado"):
        bib.registrar_prestamo("70123456", "L999", HOY)


def test_devolucion_libera_el_libro(bib):
    bib.registrar_prestamo("70123456", "L002", HOY)
    p = bib.registrar_devolucion("l002", HOY + timedelta(days=3))  # código en minúsculas
    assert p.devuelto_a_tiempo()
    assert bib.repo.obtener_libro("L002").esta_disponible()
    with pytest.raises(ValueError, match="no tiene un préstamo activo"):
        bib.registrar_devolucion("L002", HOY)


def test_listar_vencidos(bib):
    bib.registrar_prestamo("71234567", "L001", HOY)
    bib.registrar_prestamo("70123456", "L002", HOY)
    vencidos = bib.listar_vencidos(HOY + timedelta(days=10))
    assert [p.libro.codigo for p in vencidos] == ["L001"]  # solo el del menor (7 días)


def test_altas_duplicadas_y_menor_sin_apoderado(bib):
    with pytest.raises(ValueError):
        bib.registrar_lector("70123456", "Otra persona")
    with pytest.raises(ValueError):
        bib.registrar_lector("72222222", "Niño", menor=True)
    with pytest.raises(ValueError):
        bib.registrar_libro("L001", "Repetido")


def test_buscar_libros(bib):
    assert [b.codigo for b in bib.buscar_libros("vargas")] == ["L002"]
    assert len(bib.buscar_libros("")) == 2


def test_indicadores_funcionales(bib):
    bib.registrar_prestamo("70123456", "L002", HOY)
    bib.registrar_devolucion("L002", HOY + timedelta(days=20))  # tarde (14 días)
    bib.registrar_prestamo("70123456", "L002", HOY + timedelta(days=20))
    bib.registrar_devolucion("L002", HOY + timedelta(days=25))  # a tiempo
    bib.registrar_prestamo("71234567", "L001", HOY)
    prestamos = bib.repo.listar_prestamos()

    assert reportes.libros_mas_prestados(prestamos, 1) == [("La ciudad y los perros", 2)]
    assert reportes.porcentaje_devolucion_a_tiempo(prestamos) == 50.0
    assert reportes.prestamos_por_genero(prestamos) == {"Novela": 2, "Cuentos infantiles": 1}
    assert reportes.prestamos_por_tipo_lector(prestamos) == {"ADULTO": 2, "MENOR": 1}
    r = reportes.resumen(prestamos, HOY + timedelta(days=30))
    assert r["total"] == 3 and r["activos"] == 1 and r["vencidos"] == 1


def test_reportes_no_modifican_la_lista(bib):
    bib.registrar_prestamo("70123456", "L001", HOY)
    prestamos = bib.repo.listar_prestamos()
    antes = list(prestamos)
    reportes.resumen(prestamos)
    assert prestamos == antes  # funciones puras


def test_indicadores_sin_datos():
    assert reportes.porcentaje_devolucion_a_tiempo([]) == 0.0
    assert reportes.libros_mas_prestados([]) == []
