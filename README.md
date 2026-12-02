# BiblioVES

Sistema de escritorio para la gestión de préstamos de la **Biblioteca Municipal Mario Vargas Llosa**
(Villa El Salvador, Lima).

- **Backend:** Python orientado a objetos + **FastAPI**
- **Base de datos:** **PostgreSQL 17** en **Docker**
- **Frontend:** **React + Vite + TypeScript + Tailwind CSS** (shadcn/ui, TanStack Query, Recharts)
- **Escritorio:** ventana nativa con **pywebview**

> Proyecto final · Lenguajes de Programación · Ingeniería de Software · UTP Campus Lima Sur · 2026-II

![Panel de indicadores](docs/capturas/panel.png)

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

- **POO**, en `backend/biblioves/modelos.py`:
  - Abstracción: `Persona`, `Lector` y `Repositorio` son clases abstractas (`ABC`).
  - Encapsulamiento: `_dni`, `_nombre` y `_telefono` son protegidos y se exponen con `@property`.
  - Herencia: `Persona → Lector → LectorAdulto / LectorMenor`.
  - Polimorfismo: `dias_prestamo()` (14/7) y `contacto_aviso()` (el menor avisa al apoderado);
    `PostgresRepositorio` y `MemoriaRepositorio` cumplen la misma interfaz.
- **Programación funcional**, en `backend/biblioves/reportes.py`: indicadores con funciones puras,
  `map`, `filter`, `reduce` y `lambda`.

## Estructura del monorepo

```
biblioves/
├── backend/                 # Python · FastAPI
│   ├── biblioves/
│   │   ├── modelos.py       # Clases del dominio (POO)
│   │   ├── biblioteca.py    # Reglas de negocio del préstamo
│   │   ├── reportes.py      # Indicadores (programación funcional)
│   │   ├── repositorio.py   # Repositorio abstracto + PostgreSQL + memoria
│   │   ├── conexion.py      # Lee DATABASE_URL y elige PostgreSQL o modo demo
│   │   ├── esquemas.py      # Contrato JSON de la API (Pydantic)
│   │   ├── api.py           # Rutas REST (FastAPI)
│   │   └── datos_demo.py    # Catálogo, lectores e historial de ejemplo
│   └── tests/               # pytest: dominio, reglas, API e integración con PostgreSQL
├── frontend/                # React + Vite + TypeScript + Tailwind
│   └── src/
│       ├── pages/           # Panel, Préstamos, Devoluciones, Vencidos, Catálogo, Lectores
│       ├── components/      # Layout, barra lateral y componentes shadcn/ui
│       └── lib/             # Cliente de la API y consultas (TanStack Query)
├── desktop/escritorio.py    # Abre el sistema en una ventana nativa (pywebview)
├── db/schema.sql            # Modelo físico de PostgreSQL
├── docs/arquitectura.md     # Capas, UML, modelo relacional, flujo, API y pruebas
├── Dockerfile               # Compila el frontend y lo sirve junto con la API
└── docker-compose.yml       # PostgreSQL + aplicación
```

La arquitectura, el diagrama UML, el modelo relacional y el flujo están en
[`docs/arquitectura.md`](docs/arquitectura.md).

## Puesta en marcha con Docker (recomendado)

Requisitos: [Docker Desktop](https://www.docker.com/products/docker-desktop/) (o Docker Engine con
Compose).

```bash
cp .env.example .env          # cambia POSTGRES_PASSWORD (y la misma clave en DATABASE_URL)
docker compose up -d --build
```

- Aplicación: <http://localhost:8000> (catálogo público; el personal y los lectores entran en `/login`)
- Documentación de la API (Swagger): <http://localhost:8000/docs>

La primera vez Docker crea las tablas con `db/schema.sql` y, con `SEMBRAR_DEMO=true`, carga el
catálogo y los préstamos de ejemplo. Los datos se guardan en el volumen `pgdata`.

```bash
docker compose logs -f app    # ver el log
docker compose down           # detener (los datos se conservan)
docker compose down -v        # detener y borrar la base
```

Si el puerto 5432 ya está ocupado en tu PC, cambia `DB_PORT` en `.env` (por ejemplo `5433`) y
usa ese mismo puerto en `DATABASE_URL`.

## Cuentas y roles

| Rol | Entra a | Puede |
|---|---|---|
| Administrador | `/app` | Todo lo del bibliotecario y crear cuentas |
| Bibliotecario | `/app` | Préstamos, devoluciones, vencidos, catálogo, lectores y panel |
| Lector | `/my-account` | Ver sus préstamos y hasta cuándo devolverlos (usuario = su DNI) |

Con `SEMBRAR_DEMO=true` se crean cuentas de prueba: `admin` / `admin123`, `bibliotecaria` / `biblio123`
y los lectores `70123456` y `71234567` con `lector123`. En producción usa `SEMBRAR_DEMO=false` y define
`ADMIN_CLAVE` y `BIBLIOVES_SECRETO` en `.env`.

## Portadas

Las portadas salen de [Open Library](https://openlibrary.org/developers/api) (gratis, sin clave). Al arrancar
se buscan las que falten (`PORTADAS=false` lo desactiva) y también a mano:
`python -m biblioves.portadas` desde `backend/`. Si una edición no es la correcta, en **Catálogo** se hace
clic en la portada y se pega otro enlace.

## Aplicación de escritorio

Abre el sistema en una ventana propia, sin navegador. Usa la base de `DATABASE_URL`; sin ella abre
en **modo demo** con datos en memoria.

```bash
# 1) Interfaz (una vez, o cuando cambie el frontend)
cd frontend && pnpm install && pnpm build && cd ..

# 2) Python 3.11+
python -m venv .venv
.venv\Scripts\activate            # Windows  ·  source .venv/bin/activate en Linux/macOS
pip install -r desktop/requirements.txt

# 3) Base de datos (solo el contenedor de PostgreSQL) y la ventana
docker compose up -d db
python desktop/escritorio.py
```

## Desarrollo

```bash
docker compose up -d db                         # PostgreSQL

cd backend
pip install -r requirements-dev.txt
uvicorn biblioves.api:app --reload              # API en :8000

cd frontend
pnpm install
pnpm dev                                        # interfaz en :5173 (reenvía /api al backend)
```

## Pruebas

```bash
cd backend
pytest                                          # dominio, reglas y API (sin base de datos)
```

`tests/test_postgres.py` prueba el ciclo completo contra PostgreSQL real y **vacía las tablas** de
la base que recibe, así que usa una base de pruebas aparte, nunca la real:

```bash
docker compose exec db psql -U biblioves -c "CREATE DATABASE biblioves_test"
docker compose exec db psql -U biblioves -d biblioves_test -f /docker-entrypoint-initdb.d/01_schema.sql
TEST_DATABASE_URL=postgresql://biblioves:CLAVE@localhost:5432/biblioves_test pytest
```

## Publicar en un servidor

1. Instala Docker en el servidor y clona el repositorio.
2. Crea `.env` con una contraseña larga en `POSTGRES_PASSWORD` y `SEMBRAR_DEMO=false` si no quieres
   datos de ejemplo.
3. `docker compose up -d --build`.
4. Pon un proxy con HTTPS delante del puerto `APP_PORT` (Caddy, Nginx o Cloudflare Tunnel).
   PostgreSQL solo escucha en `127.0.0.1` del servidor: no queda expuesto a Internet.

> En producción usa `SEMBRAR_DEMO=false` y define `ADMIN_CLAVE` y `BIBLIOVES_SECRETO` en `.env`:
> sin cuentas de prueba, solo el administrador entra y crea las demás.

## Datos de ejemplo

El modo demo y `SEMBRAR_DEMO=true` cargan 15 libros de literatura peruana y universal, 7 lectores
(adultos y menores con apoderado) y 19 préstamos, dos de ellos vencidos para mostrar los
recordatorios. Los DNI y teléfonos son ficticios.
