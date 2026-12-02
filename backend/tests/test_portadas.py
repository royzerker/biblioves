"""Portadas: elección del resultado de Open Library, sin salir a internet."""

import io
import json

from biblioves import datos_demo, portadas
from biblioves.repositorio import MemoriaRepositorio


def respuesta(docs):
    class R(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    return lambda pedido, timeout: R(json.dumps({"docs": docs}).encode())


def test_prefiere_el_titulo_exacto_con_portada(monkeypatch):
    monkeypatch.setattr(portadas, "urlopen", respuesta([
        {"title": "Paco Yunque y otros cuentos", "cover_i": 1},
        {"title": "Paco Yunque"},
        {"title": "PACO YUNQUE", "cover_i": 2},
    ]))
    assert portadas.buscar_portada("Paco Yunque", "César Vallejo") == "https://covers.openlibrary.org/b/id/2-L.jpg"


def test_sin_red_no_falla(monkeypatch):
    def caida(*a, **k):
        raise OSError("sin conexión")
    monkeypatch.setattr(portadas, "urlopen", caida)
    assert portadas.buscar_portada("El principito") == ""


def test_completar_guarda_solo_las_encontradas(monkeypatch):
    repo = MemoriaRepositorio()
    datos_demo.cargar(repo)
    monkeypatch.setattr(portadas, "buscar_portada", lambda t, a="": "https://x/1.jpg" if t == "El principito" else "")
    assert portadas.completar_portadas(repo) == 1
    assert repo.obtener_libro("L001").portada == "https://x/1.jpg"
    assert repo.obtener_libro("L002").portada == ""
