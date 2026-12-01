"""Pruebas de la API REST con el repositorio en memoria (sin base de datos)."""

import pytest
from fastapi.testclient import TestClient

from biblioves import datos_demo
from biblioves.api import app
from biblioves.biblioteca import Biblioteca
from biblioves.repositorio import MemoriaRepositorio


@pytest.fixture
def cliente():
    repo = MemoriaRepositorio()
    datos_demo.cargar(repo)
    app.state.biblioteca = Biblioteca(repo)
    with TestClient(app) as c:
        yield c
    del app.state.biblioteca


def test_estado_en_modo_demo(cliente):
    r = cliente.get("/api/estado").json()
    assert r["base_de_datos"] is False
    assert r["libros"] == len(datos_demo.LIBROS)


def test_busca_libros(cliente):
    r = cliente.get("/api/libros", params={"q": "vargas"}).json()
    assert {b["codigo"] for b in r} == {"L002", "L013"}


def test_prestamo_y_devolucion(cliente):
    r = cliente.post("/api/prestamos", json={"dni": "75678901", "codigo": "L015"})
    assert r.status_code == 201
    p = r.json()
    assert p["activo"] and p["libro"]["estado"] == "PRESTADO"
    assert p["whatsapp"].startswith("https://wa.me/51923456781")

    r = cliente.post("/api/devoluciones", json={"codigo": "l015"})
    assert r.status_code == 200
    assert r.json()["fecha_devolucion"] is not None


def test_regla_de_negocio_devuelve_400(cliente):
    # Jorge Ramírez tiene un préstamo vencido: no puede llevarse otro libro
    r = cliente.post("/api/prestamos", json={"dni": "74567890", "codigo": "L015"})
    assert r.status_code == 400
    assert "vencido" in r.json()["detail"]


def test_dni_invalido_es_422(cliente):
    assert cliente.post("/api/lectores", json={"dni": "123", "nombre": "X"}).status_code == 422


def test_menor_sin_apoderado(cliente):
    r = cliente.post("/api/lectores", json={"dni": "77777777", "nombre": "Ana", "menor": True})
    assert r.status_code == 400


def test_vencidos_e_indicadores(cliente):
    vencidos = cliente.get("/api/prestamos", params={"estado": "vencidos"}).json()
    assert {p["libro"]["codigo"] for p in vencidos} == {"L006", "L009"}
    ind = cliente.get("/api/indicadores").json()
    assert ind["total"] == len(datos_demo.HISTORIAL)
    assert ind["vencidos"] == 2
    assert ind["mas_prestados"][0]["cantidad"] >= ind["mas_prestados"][-1]["cantidad"]
