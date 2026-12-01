"""Elige el repositorio según la configuración (variables de entorno o .env).

- DATABASE_URL definida → PostgreSQL (el contenedor Docker).
- Sin DATABASE_URL      → modo demo con datos en memoria (sin servidor).
- SEMBRAR_DEMO=true     → si la base está vacía, la llena con los datos de ejemplo.
"""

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
    # Junto al ejecutable, en la raíz del monorepo o en backend/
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
        if os.getenv("SEMBRAR_DEMO", "").lower() in ("1", "true", "si", "sí") and not repo.listar_libros():
            datos_demo.cargar(repo)
        return repo

    repo = MemoriaRepositorio()
    datos_demo.cargar(repo)
    return repo
