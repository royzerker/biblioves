"""Pruebas de la API REST con el repositorio en memoria (sin base de datos)."""

import pytest
from fastapi.testclient import TestClient

from biblioves import datos_demo
from biblioves.api import app
from biblioves.biblioteca import Biblioteca
from biblioves.repositorio import MemoriaRepositorio


@pytest.fixture
def anonimo():
    repo = MemoriaRepositorio()
    datos_demo.cargar(repo)
    app.state.biblioteca = Biblioteca(repo)
    with TestClient(app) as c:
        yield c
    del app.state.biblioteca


def ingresar(c: TestClient, usuario: str, clave: str) -> TestClient:
    token = c.post("/api/session", json={"usuario": usuario, "clave": clave}).json()["token"]
    c.headers["Authorization"] = f"Bearer {token}"
    return c


@pytest.fixture
def cliente(anonimo):
    return ingresar(anonimo, "bibliotecaria", "biblio123")


def test_estado_en_modo_demo(cliente):
    r = cliente.get("/api/status").json()
    assert r["base_de_datos"] is False
    assert r["libros"] == len(datos_demo.LIBROS)


def test_busca_libros(cliente):
    r = cliente.get("/api/books", params={"q": "vargas"}).json()
    assert {b["codigo"] for b in r} == {"L002", "L013"}


def test_prestamo_y_devolucion(cliente):
    r = cliente.post("/api/loans", json={"dni": "75678901", "codigo": "L015"})
    assert r.status_code == 201
    p = r.json()
    assert p["activo"] and p["libro"]["estado"] == "PRESTADO"
    assert p["whatsapp"].startswith("https://wa.me/51923456781")

    r = cliente.post("/api/returns", json={"codigo": "l015"})
    assert r.status_code == 200
    assert r.json()["fecha_devolucion"] is not None


def test_regla_de_negocio_devuelve_400(cliente):
    # Jorge Ramírez tiene un préstamo vencido: no puede llevarse otro libro
    r = cliente.post("/api/loans", json={"dni": "74567890", "codigo": "L015"})
    assert r.status_code == 400
    assert "vencido" in r.json()["detail"]


def test_dni_invalido_es_422(cliente):
    assert cliente.post("/api/readers", json={"dni": "123", "nombre": "X"}).status_code == 422


def test_menor_sin_apoderado(cliente):
    r = cliente.post("/api/readers", json={"dni": "77777777", "nombre": "Ana", "menor": True})
    assert r.status_code == 400


def test_vencidos_e_indicadores(cliente):
    vencidos = cliente.get("/api/loans", params={"status": "overdue"}).json()
    assert {p["libro"]["codigo"] for p in vencidos} == {"L006", "L009"}
    ind = cliente.get("/api/stats").json()
    assert ind["total"] == len(datos_demo.HISTORIAL)
    assert ind["vencidos"] == 2
    assert ind["mas_prestados"][0]["cantidad"] >= ind["mas_prestados"][-1]["cantidad"]


def test_catalogo_publico_y_mostrador_protegido(anonimo):
    assert anonimo.get("/api/books").status_code == 200
    assert anonimo.get("/api/books/featured").status_code == 200
    assert anonimo.get("/api/loans").status_code == 401
    assert anonimo.post("/api/returns", json={"codigo": "L006"}).status_code == 401


def test_clave_incorrecta(anonimo):
    r = anonimo.post("/api/session", json={"usuario": "admin", "clave": "otra"})
    assert r.status_code == 401
    assert "incorrectos" in r.json()["detail"]


def test_lector_ve_solo_sus_prestamos(anonimo):
    c = ingresar(anonimo, "70123456", "lector123")
    assert c.get("/api/session").json()["rol"] == "LECTOR"
    assert {p["lector"]["dni"] for p in c.get("/api/me/loans").json()} == {"70123456"}
    assert c.get("/api/loans").status_code == 403


def test_solo_el_admin_gestiona_cuentas(cliente):
    assert cliente.get("/api/accounts").status_code == 403
    admin = ingresar(cliente, "admin", "admin123")
    nueva = {"rol": "BIBLIOTECARIO", "usuario": "pedro", "nombre": "Pedro Ríos", "clave": "secreta1"}
    assert admin.post("/api/accounts", json=nueva).status_code == 201
    assert admin.post("/api/accounts", json=nueva).status_code == 400
    assert ingresar(admin, "pedro", "secreta1").get("/api/loans").status_code == 200


def test_cambiar_portada(cliente):
    r = cliente.patch("/api/books/L001/cover", json={"portada": "https://example.com/p.jpg"})
    assert r.status_code == 200 and r.json()["portada"] == "https://example.com/p.jpg"
    assert cliente.patch("/api/books/L001/cover", json={"portada": "http://inseguro"}).status_code == 400
