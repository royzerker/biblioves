"""Elige el repositorio según la configuración (variables de entorno o .env)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from .repositorio import MemoriaRepositorio, PostgresRepositorio, Repositorio

BACKEND = Path(__file__).resolve().parent.parent


def cargar_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    for carpeta in (Path(sys.executable).parent, BACKEND.parent, BACKEND):
        if (carpeta / ".env").exists():
            load_dotenv(carpeta / ".env")
            return


def crear_repositorio(forzar_demo: bool = False) -> Repositorio:
    from . import datos_demo

    cargar_env()
    url = os.getenv("DATABASE_URL", "").strip()
    if url and not forzar_demo:
        repo = PostgresRepositorio(url)
        if os.getenv("SEMBRAR_DEMO", "").lower() in ("1", "true", "si", "sí"):
            if not repo.listar_libros():
                datos_demo.cargar(repo)
            datos_demo.cargar_cuentas(repo)
        crear_administrador(repo)
        return repo

    repo = MemoriaRepositorio()
    datos_demo.cargar(repo)
    return repo


def crear_administrador(repo: Repositorio) -> None:
    """Primera puesta en marcha: sin cuentas no se podría entrar al sistema."""
    from .modelos import ADMIN, crear_cuenta
    from .seguridad import hash_clave

    if repo.listar_cuentas():
        return
    clave = os.getenv("ADMIN_CLAVE", "").strip()
    if not clave:
        print("Aviso: no hay cuentas. Define ADMIN_CLAVE en .env para crear el administrador.", file=sys.stderr)
        return
    usuario = os.getenv("ADMIN_USUARIO", "admin").strip() or "admin"
    repo.guardar_cuenta(crear_cuenta(ADMIN, usuario, "Administración", hash_clave(clave)))
