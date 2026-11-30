"""Elige el repositorio según la configuración (.env).

Con SUPABASE_URL y SUPABASE_KEY definidos se conecta a la nube; si faltan, arranca
en modo demo con datos en memoria para poder mostrar el sistema sin internet.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from .repositorio import MemoriaRepositorio, Repositorio, SupabaseRepositorio

RAIZ = Path(__file__).resolve().parent.parent


def crear_repositorio(forzar_demo: bool = False) -> Repositorio:
    try:
        from dotenv import load_dotenv

        # Junto al .exe (versión empaquetada) o en la raíz del proyecto
        for carpeta in (Path(sys.executable).parent, RAIZ):
            if (carpeta / ".env").exists():
                load_dotenv(carpeta / ".env")
                break
    except ImportError:
        pass

    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_KEY", "").strip()
    if url and key and not forzar_demo:
        return SupabaseRepositorio(url, key)

    from . import datos_demo

    repo = MemoriaRepositorio()
    datos_demo.cargar(repo)
    return repo
