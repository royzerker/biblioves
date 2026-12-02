"""Cuentas de acceso: roles (polimorfismo), contraseñas y sesiones."""

import pytest

from biblioves import datos_demo, seguridad
from biblioves.biblioteca import Biblioteca
from biblioves.modelos import Cuenta, CuentaAdministrador, CuentaBibliotecario, crear_cuenta
from biblioves.repositorio import MemoriaRepositorio


@pytest.fixture
def bib():
    repo = MemoriaRepositorio()
    datos_demo.cargar(repo)
    return Biblioteca(repo)


def test_cuenta_es_abstracta():
    with pytest.raises(TypeError):
        Cuenta("ana", "Ana", "x")


def test_permisos_por_rol():
    admin = crear_cuenta("ADMIN", "admin", "Admin", "x")
    biblio = crear_cuenta("BIBLIOTECARIO", "rosa", "Rosa", "x")
    lector = crear_cuenta("LECTOR", "70123456", "Carmen", "x", "70123456")
    assert isinstance(admin, CuentaBibliotecario) and isinstance(admin, CuentaAdministrador)
    assert admin.puede("gestionar_cuentas") and not biblio.puede("gestionar_cuentas")
    assert biblio.puede("atender_mostrador") and not lector.puede("atender_mostrador")
    assert lector.puede("ver_mis_prestamos")


def test_lector_necesita_dni():
    with pytest.raises(ValueError):
        crear_cuenta("LECTOR", "carmen", "Carmen", "x")


def test_la_clave_se_guarda_como_hash():
    h = seguridad.hash_clave("secreta1")
    assert "secreta1" not in h
    assert seguridad.verificar_clave("secreta1", h)
    assert not seguridad.verificar_clave("otra", h)


def test_token_firmado_y_con_vencimiento():
    token = seguridad.crear_token("rosa", "BIBLIOTECARIO", ahora=1000)
    assert seguridad.leer_token(token, ahora=2000)["u"] == "rosa"
    assert seguridad.leer_token(token, ahora=1000 + seguridad.DURACION_SESION + 1) is None
    cuerpo, firma = token.split(".")
    assert seguridad.leer_token(cuerpo + "." + firma[::-1], ahora=2000) is None


def test_autenticar(bib):
    assert bib.autenticar("Admin", "admin123").ROL == "ADMIN"
    with pytest.raises(ValueError, match="incorrectos"):
        bib.autenticar("admin", "mala")
    with pytest.raises(ValueError, match="incorrectos"):
        bib.autenticar("nadie", "admin123")


def test_cuenta_de_lector_requiere_lector_registrado(bib):
    with pytest.raises(ValueError, match="Primero registra"):
        bib.registrar_cuenta("LECTOR", "99999999", "X", "secreta1", "99999999")
