"""API REST de BiblioVES (FastAPI)."""

from __future__ import annotations

import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import reportes, seguridad
from .biblioteca import Biblioteca
from .conexion import crear_repositorio
from .esquemas import (CambioPortada, Conteo, Credenciales, CuentaNueva, CuentaSalida, Destacado, Devolucion, Estado,
                       Indicadores, LectorNuevo, LectorSalida, LibroNuevo, LibroSalida, PrestamoNuevo,
                       PrestamoSalida, Sesion)
from .modelos import Cuenta
from .portadas import buscar_portada, completar_portadas
from .repositorio import MemoriaRepositorio


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    if not hasattr(app.state, "biblioteca"):
        repo = crear_repositorio()
        app.state.biblioteca = Biblioteca(repo)
        if os.getenv("PORTADAS", "true").lower() != "false":
            threading.Thread(target=completar_portadas, args=(repo,), daemon=True).start()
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


def cuenta_actual(authorization: str = Header(default=""), bib: Biblioteca = Depends(biblioteca)) -> Cuenta:
    datos = seguridad.leer_token(authorization.removeprefix("Bearer ").strip())
    cuenta = bib.repo.obtener_cuenta(datos["u"]) if datos else None
    if cuenta is None:
        raise HTTPException(401, "Inicia sesión para continuar")
    return cuenta


def con_permiso(accion: str):
    def verificar(cuenta: Cuenta = Depends(cuenta_actual)) -> Cuenta:
        if not cuenta.puede(accion):
            raise HTTPException(403, "Tu cuenta no tiene acceso a esta sección")
        return cuenta
    return verificar


mostrador = [Depends(con_permiso("atender_mostrador"))]


@app.post("/api/session", response_model=Sesion, tags=["session"])
def iniciar_sesion(datos: Credenciales, bib: Biblioteca = Depends(biblioteca)):
    try:
        cuenta = bib.autenticar(datos.usuario, datos.clave)
    except ValueError as error:
        raise HTTPException(401, str(error)) from None
    return Sesion(token=seguridad.crear_token(cuenta.usuario, cuenta.ROL), cuenta=CuentaSalida.desde(cuenta))


@app.get("/api/session", response_model=CuentaSalida, tags=["session"])
def mi_sesion(cuenta: Cuenta = Depends(cuenta_actual)):
    return CuentaSalida.desde(cuenta)


@app.get("/api/me/loans", response_model=list[PrestamoSalida], tags=["session"])
def mis_prestamos(cuenta: Cuenta = Depends(con_permiso("ver_mis_prestamos")),
                  bib: Biblioteca = Depends(biblioteca)):
    return [PrestamoSalida.desde(p) for p in reversed(bib.prestamos_de(cuenta.dni))]


@app.get("/api/accounts", response_model=list[CuentaSalida], tags=["accounts"],
         dependencies=[Depends(con_permiso("gestionar_cuentas"))])


def listar_cuentas(bib: Biblioteca = Depends(biblioteca)):
    return [CuentaSalida.desde(c) for c in bib.repo.listar_cuentas()]


@app.post("/api/accounts", response_model=CuentaSalida, status_code=201, tags=["accounts"],
          dependencies=[Depends(con_permiso("gestionar_cuentas"))])


def crear_cuenta(datos: CuentaNueva, bib: Biblioteca = Depends(biblioteca)):
    return CuentaSalida.desde(bib.registrar_cuenta(datos.rol, datos.usuario, datos.nombre, datos.clave, datos.dni))


@app.get("/api/books/featured", response_model=list[Destacado], tags=["books"])
def destacados(bib: Biblioteca = Depends(biblioteca)):
    return [Destacado(titulo=t, veces=n) for t, n in reportes.libros_mas_prestados(bib.repo.listar_prestamos(), 6)]


@app.get("/api/status", response_model=Estado, tags=["system"])
def estado(bib: Biblioteca = Depends(biblioteca)):
    return Estado(repositorio=bib.repo.nombre,
                  base_de_datos=not isinstance(bib.repo, MemoriaRepositorio),
                  libros=len(bib.repo.listar_libros()), lectores=len(bib.repo.listar_lectores()))


@app.get("/api/books", response_model=list[LibroSalida], tags=["books"])
def listar_libros(q: str = "", bib: Biblioteca = Depends(biblioteca)):
    return [LibroSalida.desde(b) for b in bib.buscar_libros(q)]


@app.post("/api/books", response_model=LibroSalida, status_code=201, tags=["books"], dependencies=mostrador)
def crear_libro(datos: LibroNuevo, bib: Biblioteca = Depends(biblioteca)):
    portada = datos.portada or buscar_portada(datos.titulo, datos.autor)
    return LibroSalida.desde(bib.registrar_libro(datos.codigo, datos.titulo, datos.autor, datos.genero, portada))


@app.patch("/api/books/{codigo}/cover", response_model=LibroSalida, tags=["books"], dependencies=mostrador)
def cambiar_portada(codigo: str, datos: CambioPortada, bib: Biblioteca = Depends(biblioteca)):
    libro = bib.repo.obtener_libro(codigo)
    portada = datos.portada or (buscar_portada(libro.titulo, libro.autor) if libro else "")
    return LibroSalida.desde(bib.cambiar_portada(codigo, portada))


@app.get("/api/readers", response_model=list[LectorSalida], tags=["readers"], dependencies=mostrador)
def listar_lectores(bib: Biblioteca = Depends(biblioteca)):
    return [LectorSalida.desde(l) for l in bib.repo.listar_lectores()]


@app.post("/api/readers", response_model=LectorSalida, status_code=201, tags=["readers"], dependencies=mostrador)
def crear_lector(datos: LectorNuevo, bib: Biblioteca = Depends(biblioteca)):
    lector = bib.registrar_lector(datos.dni, datos.nombre, datos.telefono, datos.menor, datos.apoderado)
    return LectorSalida.desde(lector)


@app.get("/api/readers/{dni}/loans", response_model=list[PrestamoSalida], tags=["readers"], dependencies=mostrador)
def prestamos_del_lector(dni: str, bib: Biblioteca = Depends(biblioteca)):
    return [PrestamoSalida.desde(p) for p in reversed(bib.prestamos_de(dni))]


@app.get("/api/loans", response_model=list[PrestamoSalida], tags=["loans"], dependencies=mostrador)
def listar_prestamos(status: Literal["all", "active", "overdue"] = "all",
                     bib: Biblioteca = Depends(biblioteca)):
    consultas = {"all": bib.repo.listar_prestamos, "active": bib.prestamos_activos, "overdue": bib.listar_vencidos}
    return [PrestamoSalida.desde(p) for p in reversed(consultas[status]())]


@app.post("/api/loans", response_model=PrestamoSalida, status_code=201, tags=["loans"], dependencies=mostrador)
def registrar_prestamo(datos: PrestamoNuevo, bib: Biblioteca = Depends(biblioteca)):
    return PrestamoSalida.desde(bib.registrar_prestamo(datos.dni, datos.codigo))


@app.post("/api/returns", response_model=PrestamoSalida, tags=["loans"], dependencies=mostrador)
def registrar_devolucion(datos: Devolucion, bib: Biblioteca = Depends(biblioteca)):
    return PrestamoSalida.desde(bib.registrar_devolucion(datos.codigo))


def _conteos(pares) -> list[Conteo]:
    return [Conteo(nombre=n, cantidad=c) for n, c in sorted(pares, key=lambda par: -par[1])]


@app.get("/api/stats", response_model=Indicadores, tags=["stats"],
         dependencies=[Depends(con_permiso("ver_indicadores"))])


def indicadores(bib: Biblioteca = Depends(biblioteca)):
    prestamos = bib.repo.listar_prestamos()
    return Indicadores(
        **reportes.resumen(prestamos),
        mas_prestados=_conteos(reportes.libros_mas_prestados(prestamos)),
        por_genero=_conteos(reportes.prestamos_por_genero(prestamos).items()),
        por_tipo_lector=_conteos(reportes.prestamos_por_tipo_lector(prestamos).items()),
    )


# El backend también sirve el frontend compilado (Docker y escritorio).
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
