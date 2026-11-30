"""Los datos de ejemplo son coherentes: estados de libros y vencidos esperados."""

from datetime import date

from biblioves import datos_demo
from biblioves.biblioteca import Biblioteca
from biblioves.repositorio import MemoriaRepositorio


def test_datos_demo_coherentes():
    hoy = date(2026, 11, 30)
    repo = MemoriaRepositorio()
    datos_demo.cargar(repo, hoy)
    bib = Biblioteca(repo)
    activos = {p.libro.codigo for p in bib.prestamos_activos()}
    prestados = {b.codigo for b in repo.listar_libros() if not b.esta_disponible()}
    assert activos == prestados
    assert len(bib.listar_vencidos(hoy)) == 2
