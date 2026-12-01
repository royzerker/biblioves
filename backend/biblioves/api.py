"""API REST de BiblioVES (FastAPI).

La API es una capa delgada: recibe JSON, llama a la clase Biblioteca (reglas de
negocio) y devuelve los objetos del dominio convertidos con los esquemas.

    uvicorn biblioves.api:app --reload          # desarrollo (desde backend/)

Documentación interactiva en http://localhost:8000/docs
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import reportes
from .biblioteca import Biblioteca
from .conexion import crear_repositorio
from .esquemas import (Conteo, Devolucion, Estado, Indicadores, LectorNuevo, LectorSalida,
                       LibroNuevo, LibroSalida, PrestamoNuevo, PrestamoSalida)
from .repositorio import MemoriaRepositorio


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    # Un solo objeto Biblioteca para toda la aplicación, creado al arrancar
    if not hasattr(app.state, "biblioteca"):
        app.state.biblioteca = Biblioteca(crear_repositorio())
    yield


app = FastAPI(title="BiblioVES API", version="2.0.0", lifespan=ciclo_de_vida,
              description="Préstamos de la Biblioteca Municipal Mario Vargas Llosa (VES).")

origenes = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origenes, allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(ValueError)
async def regla_incumplida(_: Request, error: ValueError):
    """Las reglas de negocio lanzan ValueError: se devuelven como 400 con el motivo."""
    return JSONResponse(status_code=400, content={"detail": str(error)})


def biblioteca(request: Request) -> Biblioteca:
    return request.app.state.biblioteca


# ---------------------------------------------------------------------- estado
@app.get("/api/estado", response_model=Estado, tags=["sistema"])
def estado(bib: Biblioteca = Depends(biblioteca)):
    return Estado(repositorio=bib.repo.nombre,
                  base_de_datos=not isinstance(bib.repo, MemoriaRepositorio),
                  libros=len(bib.repo.listar_libros()), lectores=len(bib.repo.listar_lectores()))


# ---------------------------------------------------------------------- libros
@app.get("/api/libros", response_model=list[LibroSalida], tags=["catálogo"])
def listar_libros(q: str = "", bib: Biblioteca = Depends(biblioteca)):
    return [LibroSalida.desde(b) for b in bib.buscar_libros(q)]


@app.post("/api/libros", response_model=LibroSalida, status_code=201, tags=["catálogo"])
def crear_libro(datos: LibroNuevo, bib: Biblioteca = Depends(biblioteca)):
    return LibroSalida.desde(bib.registrar_libro(datos.codigo, datos.titulo, datos.autor, datos.genero))


# -------------------------------------------------------------------- lectores
@app.get("/api/lectores", response_model=list[LectorSalida], tags=["lectores"])
def listar_lectores(bib: Biblioteca = Depends(biblioteca)):
    return [LectorSalida.desde(l) for l in bib.repo.listar_lectores()]


@app.post("/api/lectores", response_model=LectorSalida, status_code=201, tags=["lectores"])
def crear_lector(datos: LectorNuevo, bib: Biblioteca = Depends(biblioteca)):
    lector = bib.registrar_lector(datos.dni, datos.nombre, datos.telefono, datos.menor, datos.apoderado)
    return LectorSalida.desde(lector)


@app.get("/api/lectores/{dni}/prestamos", response_model=list[PrestamoSalida], tags=["lectores"])
def prestamos_del_lector(dni: str, bib: Biblioteca = Depends(biblioteca)):
    return [PrestamoSalida.desde(p) for p in reversed(bib.prestamos_de(dni))]


# ------------------------------------------------------------------- préstamos
@app.get("/api/prestamos", response_model=list[PrestamoSalida], tags=["préstamos"])
def listar_prestamos(estado: Literal["todos", "activos", "vencidos"] = "todos",
                     bib: Biblioteca = Depends(biblioteca)):
    consultas = {"todos": bib.repo.listar_prestamos, "activos": bib.prestamos_activos,
                 "vencidos": bib.listar_vencidos}
    return [PrestamoSalida.desde(p) for p in reversed(consultas[estado]())]


@app.post("/api/prestamos", response_model=PrestamoSalida, status_code=201, tags=["préstamos"])
def registrar_prestamo(datos: PrestamoNuevo, bib: Biblioteca = Depends(biblioteca)):
    return PrestamoSalida.desde(bib.registrar_prestamo(datos.dni, datos.codigo))


@app.post("/api/devoluciones", response_model=PrestamoSalida, tags=["préstamos"])
def registrar_devolucion(datos: Devolucion, bib: Biblioteca = Depends(biblioteca)):
    return PrestamoSalida.desde(bib.registrar_devolucion(datos.codigo))


# ----------------------------------------------------------------- indicadores
def _conteos(pares) -> list[Conteo]:
    return [Conteo(nombre=n, cantidad=c) for n, c in sorted(pares, key=lambda par: -par[1])]


@app.get("/api/indicadores", response_model=Indicadores, tags=["indicadores"])
def indicadores(bib: Biblioteca = Depends(biblioteca)):
    prestamos = bib.repo.listar_prestamos()
    return Indicadores(
        **reportes.resumen(prestamos),
        mas_prestados=_conteos(reportes.libros_mas_prestados(prestamos)),
        por_genero=_conteos(reportes.prestamos_por_genero(prestamos).items()),
        por_tipo_lector=_conteos(reportes.prestamos_por_tipo_lector(prestamos).items()),
    )


# ------------------------------------------------- interfaz web ya compilada
# En Docker y en la app de escritorio el backend también sirve el frontend (dist/).
DIST = Path(os.getenv("FRONTEND_DIST", Path(__file__).resolve().parents[2] / "frontend" / "dist")).resolve()

if (DIST / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{ruta:path}", include_in_schema=False)
    def interfaz(ruta: str):
        if ruta.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Ruta no encontrada"})
        archivo = DIST / ruta
        if ruta and archivo.is_file() and DIST in archivo.resolve().parents:
            return FileResponse(archivo)
        return FileResponse(DIST / "index.html")  # rutas de React Router
