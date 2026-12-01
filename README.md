# BiblioVES

Sistema de escritorio para la gestión de préstamos de la **Biblioteca Municipal Mario Vargas Llosa**
(Villa El Salvador, Lima). Está desarrollado con **Programación Orientada a Objetos en Python** y usa
una base de datos en la nube (**Supabase / PostgreSQL**).

> Proyecto final · Lenguajes de Programación · Ingeniería de Software · UTP Campus Lima Sur · 2026-II

![Registro de préstamo](docs/capturas/02_prestamo.png)

## Qué automatiza

| Antes (cuaderno) | Con BiblioVES |
|---|---|
| Se anota a mano el nombre del lector | Se ingresa el DNI y el sistema identifica al lector y su tipo |
| Nadie sabe si el lector debe libros | El préstamo se bloquea si tiene uno vencido |
| Hay que buscar en el cuaderno si el libro está prestado | El catálogo muestra Disponible / Prestado en tiempo real |
| No se registra la fecha de devolución | La fecha límite se calcula sola: 14 días (adulto) o 7 (menor) |
| No se avisa al lector | Recordatorio por WhatsApp; al apoderado si es menor |
| No hay reportes | Panel de indicadores: más prestados, % a tiempo, retraso promedio |

## Paradigmas

- **POO**, en `modelos.py`:
  - Abstracción: `Persona` y `Lector` son clases abstractas.
  - Encapsulamiento: `_dni` es protegido y se expone con `@property`.
  - Herencia: `Persona → Lector → LectorAdulto / LectorMenor`.
  - Polimorfismo: `dias_prestamo()` y `contacto_aviso()`.
- **Programación funcional**, en `reportes.py`: indicadores con funciones puras, `map`, `filter`,
  `reduce` y `lambda`.

## Estructura

```
biblioves/
├── biblioves/
│   ├── modelos.py       # Clases del dominio (POO)
│   ├── repositorio.py   # Repositorio abstracto + Supabase + Memoria
│   ├── biblioteca.py    # Reglas de negocio del préstamo
│   ├── reportes.py      # Indicadores (programación funcional)
│   ├── conexion.py      # Lee .env y elige Supabase o modo demo
│   ├── datos_demo.py    # Catálogo, lectores e historial de ejemplo
│   └── app.py           # Interfaz de escritorio (Tkinter)
├── db/schema.sql        # Modelo físico para Supabase
├── docs/
│   ├── arquitectura.md  # Capas, UML, modelo relacional, flujo y pruebas
│   ├── capturas/        # Evidencia del sistema funcionando
│   └── img/             # Código y diagramas renderizados para el informe
├── scripts/
│   ├── capturas.py      # Regenera las capturas (Windows)
│   └── actualizar_informe.py  # Inserta código, diagramas y capturas en el .docx
└── tests/               # 23 pruebas automáticas (pytest)
```

La arquitectura, el diagrama UML, el modelo relacional y el flujo están en
[`docs/arquitectura.md`](docs/arquitectura.md).

## Instalación (Windows)

1. Instala **Python 3.10 o superior** desde [python.org](https://www.python.org/downloads/) y marca
   *Add Python to PATH*. Tkinter ya viene incluido.
2. En una terminal, dentro de la carpeta del proyecto:

   ```bat
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Ejecuta la app:

   ```bat
   python -m biblioves --demo
   ```

   La opción `--demo` usa datos en memoria y no necesita internet ni Supabase.

## Base de datos en la nube (Supabase)

1. Crea una cuenta gratuita en [supabase.com](https://supabase.com) y un proyecto nuevo.
2. Abre **SQL Editor → New query**, pega el contenido de [`db/schema.sql`](db/schema.sql) y pulsa **Run**.
3. En **Project Settings → API** copia la *Project URL* y la clave **secret / service_role**.
4. Copia `.env.example` como `.env` y completa:

   ```env
   SUPABASE_URL=https://xxxxxxxx.supabase.co
   SUPABASE_KEY=tu_clave_secreta
   ```

   El archivo `.env` está en `.gitignore`: **la clave nunca se sube a GitHub**.
5. Carga los datos de ejemplo (solo la primera vez):

   ```bat
   python -m biblioves.datos_demo
   ```

6. Inicia la app sin `--demo`:

   ```bat
   python -m biblioves
   ```

   La cabecera mostrará **● Supabase (nube)**. En el panel de Supabase (**Table Editor**) se ven las
   tablas actualizándose en tiempo real.

## Pruebas

```bat
pip install -r requirements-dev.txt
python -m pytest -v
```

## Capturas

| | |
|---|---|
| ![Catálogo](docs/capturas/01_catalogo.png) | ![Devolución](docs/capturas/03_devolucion.png) |
| ![Vencidos](docs/capturas/04_vencidos.png) | ![Indicadores](docs/capturas/06_indicadores.png) |

## Ejecutable (opcional)

Para generar un `.exe` que funciona sin instalar Python:

```bat
pip install pyinstaller
pyinstaller --onefile --windowed --name BiblioVES -p . biblioves/__main__.py
```

El ejecutable queda en `dist/BiblioVES.exe`. Copia tu `.env` en la misma carpeta que el `.exe` para que
se conecte a Supabase; sin `.env` abre en modo demo.

## Autor

Roy Cerdan Diaz · Docente: Becker Alberto Saenz Lopez
