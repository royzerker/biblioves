"""BiblioVES de escritorio: abre el sistema en una ventana nativa de Windows/Linux.

Levanta la API FastAPI (que también sirve la interfaz React compilada) en un hilo
local y la muestra con pywebview, sin navegador ni barra de direcciones.

    cd frontend && pnpm build        # una vez: genera frontend/dist
    python desktop/escritorio.py     # desde la raíz del repositorio

Usa la base de datos de DATABASE_URL (.env). Sin ella abre en modo demo.
"""

from __future__ import annotations

import socket
import sys
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))

import uvicorn  # noqa: E402
import webview  # noqa: E402

from biblioves.api import DIST, app  # noqa: E402


def puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def esperar(puerto: int, segundos: float = 15) -> None:
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", puerto)) == 0:
                return
        time.sleep(0.1)
    raise SystemExit("La API no arrancó a tiempo")


def main() -> None:
    if not (DIST / "index.html").exists():
        raise SystemExit("Falta la interfaz compilada: ejecuta 'pnpm build' dentro de frontend/")

    puerto = puerto_libre()
    servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="warning"))
    threading.Thread(target=servidor.run, daemon=True).start()
    esperar(puerto)

    webview.create_window("BiblioVES · Biblioteca Municipal Mario Vargas Llosa",
                          f"http://127.0.0.1:{puerto}", width=1280, height=800, min_size=(960, 640),
                          background_color="#0b0e16")
    webview.start()          # bloquea hasta que se cierra la ventana
    servidor.should_exit = True


if __name__ == "__main__":
    main()
