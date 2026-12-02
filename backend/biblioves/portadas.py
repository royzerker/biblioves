"""Portadas de libros desde Open Library (API pública, sin clave)."""

from __future__ import annotations

import json
import sys
import unicodedata
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .repositorio import Repositorio

BUSQUEDA = "https://openlibrary.org/search.json"
PORTADA = "https://covers.openlibrary.org/b/id/{}-L.jpg"


def _normal(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def _buscar(params: dict, espera: float) -> list[dict]:
    try:
        pedido = Request(f"{BUSQUEDA}?{urlencode(params | {'fields': 'title,cover_i', 'limit': 10})}",
                         headers={"User-Agent": "BiblioVES/2.0"})
        with urlopen(pedido, timeout=espera) as r:
            return json.load(r).get("docs", [])
    except (OSError, ValueError):
        return []


def buscar_portada(titulo: str, autor: str = "", espera: float = 8) -> str:
    """URL de la portada o "" si no hay; nunca lanza error (la portada es opcional)."""
    params = {"title": titulo}
    apellido = autor.split()[-1] if autor.split() else ""
    if apellido and not autor.startswith(("Ministerio", "Santillana")):
        params["author"] = apellido
    docs = _buscar(params, espera)
    if not any(d.get("cover_i") for d in docs):
        docs = _buscar({"q": f"{titulo} {autor}".strip()}, espera)
    con_portada = [d for d in docs if d.get("cover_i")]
    exacto = [d for d in con_portada if _normal(d.get("title", "")) == _normal(titulo)]
    elegido = (exacto or con_portada or [None])[0]
    return PORTADA.format(elegido["cover_i"]) if elegido else ""


def completar_portadas(repo: Repositorio) -> int:
    hechas = 0
    for libro in repo.listar_libros():
        if not libro.portada:
            libro.portada = buscar_portada(libro.titulo, libro.autor)
            if libro.portada:
                repo.guardar_libro(libro)
                hechas += 1
    return hechas


if __name__ == "__main__":
    from .conexion import crear_repositorio

    repo = crear_repositorio()
    print(f"Portadas nuevas: {completar_portadas(repo)} en {repo.nombre}", file=sys.stderr)
