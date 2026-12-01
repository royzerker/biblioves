"""Pruebas del modelo de clases: los cuatro pilares de la POO."""

from datetime import date, timedelta
from urllib.parse import unquote

import pytest

from biblioves.modelos import (Bibliotecario, Lector, LectorAdulto, LectorMenor, Libro,
                               Notificador, Persona, Prestamo, crear_lector)

HOY = date(2026, 11, 30)


def test_abstraccion_no_se_puede_instanciar():
    with pytest.raises(TypeError):
        Persona("70123456", "Ana")
    with pytest.raises(TypeError):
        Lector("70123456", "Ana")


def test_encapsulamiento_dni_solo_lectura():
    lector = LectorAdulto("70123456", "Carmen Quispe", "987654321")
    assert lector.dni == "70123456"
    with pytest.raises(AttributeError):
        lector.dni = "99999999"


def test_dni_invalido():
    with pytest.raises(ValueError):
        LectorAdulto("123", "Ana")


def test_herencia():
    menor = LectorMenor("71234567", "Diego", "912345678", "Luis")
    assert isinstance(menor, Lector) and isinstance(menor, Persona)
    assert isinstance(Bibliotecario("70000000", "Rosa"), Persona)


def test_polimorfismo_plazos():
    lectores = [LectorAdulto("70123456", "A"), LectorMenor("71234567", "B", apoderado="C")]
    assert [l.dias_prestamo() for l in lectores] == [14, 7]


def test_fecha_limite_segun_tipo():
    libro = Libro("L001", "El principito")
    adulto = Prestamo(LectorAdulto("70123456", "A"), libro, HOY)
    menor = Prestamo(LectorMenor("71234567", "B", apoderado="C"), libro, HOY)
    assert adulto.fecha_limite == HOY + timedelta(days=14)
    assert menor.fecha_limite == HOY + timedelta(days=7)


def test_libro_no_se_presta_dos_veces():
    libro = Libro("L001", "El principito")
    libro.prestar()
    assert not libro.esta_disponible()
    with pytest.raises(ValueError):
        libro.prestar()
    libro.devolver()
    assert libro.esta_disponible()


def test_vencimiento_y_retraso():
    p = Prestamo(LectorMenor("71234567", "B", apoderado="C"), Libro("L1", "X"), HOY)
    assert not p.esta_vencido(HOY + timedelta(days=7))
    assert p.esta_vencido(HOY + timedelta(days=10))
    assert p.dias_retraso(HOY + timedelta(days=10)) == 3
    p.fecha_devolucion = HOY + timedelta(days=5)
    assert p.devuelto_a_tiempo() and not p.esta_vencido(HOY + timedelta(days=30))


def test_recordatorio_al_apoderado_del_menor():
    menor = LectorMenor("71234567", "Diego Mendoza", "912345678", "Luis Mendoza")
    enlace = Notificador.enlace_recordatorio(Prestamo(menor, Libro("L001", "El principito"), HOY))
    assert enlace.startswith("https://wa.me/51912345678?text=")
    texto = unquote(enlace)
    assert "Hola Luis Mendoza" in texto and "07/12/2026" in texto


def test_recordatorio_sin_telefono():
    with pytest.raises(ValueError):
        Notificador.enlace_recordatorio(Prestamo(LectorAdulto("70123456", "A"), Libro("L1", "X"), HOY))


def test_fabrica_de_lectores():
    assert isinstance(crear_lector("MENOR", "71234567", "B", apoderado="C"), LectorMenor)
    assert isinstance(crear_lector("ADULTO", "70123456", "A"), LectorAdulto)
    with pytest.raises(ValueError):
        crear_lector("OTRO", "70123456", "A")
