"""Abre la app, recorre las pestañas y guarda capturas en docs/capturas (solo Windows).

Uso:  python scripts/capturas.py          (con Supabase, según .env)
      python scripts/capturas.py --demo   (datos en memoria)
¡Ojo! Con Supabase registra un préstamo y una devolución reales en la base.
"""
import sys
import ctypes, os
ctypes.windll.shcore.SetProcessDpiAwareness(1)
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from PIL import ImageGrab
from biblioves.app import BiblioVESApp
from biblioves.biblioteca import Biblioteca
from biblioves.conexion import crear_repositorio

OUT = os.path.join(RAIZ, "docs", "capturas") + os.sep
os.makedirs(OUT, exist_ok=True)
app = BiblioVESApp(Biblioteca(crear_repositorio(forzar_demo="--demo" in sys.argv)))
app.geometry("1200x720+40+40")

def shot(nombre):
    app.update(); app.update_idletasks()
    app.lift(); app.attributes('-topmost', True); app.update()
    x, y = app.winfo_rootx(), app.winfo_rooty()
    w, h = app.winfo_width(), app.winfo_height()
    ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True).save(OUT + nombre)
    print("ok", nombre)

def paso(i, accion, nombre):
    def run():
        app.pestanas.select(i)
        app.update()  # procesa el cambio de pestaña (recarga la tabla) antes de actuar
        if accion: accion()
        app.after(700, lambda: shot(nombre))
    return run

def prestamo():
    t = app.prestamo
    t.dni.insert(0, "71234567"); t.ver_lector()
    t.codigo.insert(0, "L005"); t.ver_libro()
    t.registrar()

def devolucion():
    t = app.devolucion
    t.codigo.insert(0, "L007"); t.devolver()

def vencidos():
    app.vencidos.tabla.tree.selection_set("0")
    app.vencidos.tabla._resaltar()

pasos = [(0, None, "01_catalogo.png"), (1, prestamo, "02_prestamo.png"),
         (2, devolucion, "03_devolucion.png"), (3, vencidos, "04_vencidos.png"),
         (4, None, "05_lectores.png"), (5, None, "06_indicadores.png")]
for n, (i, a, nombre) in enumerate(pasos):
    app.after(1500 + n * 1500, paso(i, a, nombre))
app.after(1500 + len(pasos) * 1500 + 500, app.destroy)
app.mainloop()
