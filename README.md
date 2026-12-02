# BiblioVES

Sistema de gestión de préstamos de la **Biblioteca Municipal Mario Vargas Llosa** (Villa El Salvador, Lima):
un catálogo público para los vecinos y un panel para el personal, con inicio de sesión por roles.

- **Backend:** Python orientado a objetos + **FastAPI**
- **Base de datos:** **PostgreSQL 17** en **Docker**
- **Frontend:** **React + Vite + TypeScript + Tailwind CSS** (shadcn/ui, TanStack Query, Recharts)
- **Portadas:** [Open Library](https://openlibrary.org/developers/api) (API pública, sin clave)

> Proyecto final · Lenguajes de Programación · Ingeniería de Software · UTP Campus Lima Sur · 2026-II

![Inicio: estante y catálogo público](docs/capturas/inicio.png)

![Panel de indicadores del personal](docs/capturas/panel.png)

## Qué automatiza

| Antes (cuaderno) | Con BiblioVES |
|---|---|
| Se anota a mano el nombre del lector | Se ingresa el DNI y el sistema identifica al lector y su tipo |
| Nadie sabe si el lector debe libros | El préstamo se bloquea si tiene uno vencido |
| Hay que ir a la biblioteca para saber si un libro está | El catálogo público muestra Disponible / Prestado en tiempo real |
| No se registra la fecha de devolución | La fecha límite se calcula sola: 14 días (adulto) o 7 (menor) |
| No se avisa al lector | Recordatorio por WhatsApp; al apoderado si es menor |
| El lector no sabe hasta cuándo tiene el libro | Con su cuenta ve sus préstamos y los días que le quedan |
| No hay reportes | Panel de indicadores: más prestados, % a tiempo, retraso promedio |

## Pantallas

| Ruta | Quién | Qué hay |
|---|---|---|
| `/` | Todos | Estante de lomos, catálogo con portadas, filtro por género, cómo prestar y horario |
| `/login` | Todos | Inicio de sesión con usuario (o DNI) y contraseña |
| `/my-account` | Lector | Sus libros en casa, fecha límite, días que faltan e historial |
| `/app` | Personal | Panel de indicadores |
| `/app/loans` | Personal | Nuevo préstamo y préstamos en curso |
| `/app/returns` | Personal | Devolución por código de libro |
| `/app/overdue` | Personal | Vencidos con su recordatorio por WhatsApp |
| `/app/catalog` | Personal | Catálogo, nuevo libro y cambio de portada |
| `/app/readers` | Personal | Lectores adultos y menores con su historial |
| `/app/accounts` | Administrador | Crear cuentas de personal y de lectores |

## Cuentas y roles

| Rol | Entra a | Puede |
|---|---|---|
| Administrador | `/app` | Todo lo del bibliotecario y crear cuentas |
| Bibliotecario | `/app` | Préstamos, devoluciones, vencidos, catálogo, lectores y panel |
| Lector | `/my-account` | Ver solo sus préstamos (su usuario es su DNI) |

Las contraseñas se guardan con PBKDF2-SHA256 (nunca en texto) y la sesión es un token firmado con
HMAC, ambos con la librería estándar de Python. En la API el catálogo es público; lo demás pide
sesión (401) y el permiso del rol (403).

Con `SEMBRAR_DEMO=true` se crean cuentas de prueba: `admin` / `admin123`, `bibliotecaria` / `biblio123`
y los lectores `70123456` y `71234567` con `lector123`.

## Paradigmas

- **POO**, en `backend/biblioves/modelos.py`:
  - Abstracción: `Persona`, `Lector`, `Cuenta` y `Repositorio` son clases abstractas (`ABC`).
  - Encapsulamiento: `_dni`, `_nombre`, `_telefono` y el hash de la contraseña son protegidos y se
    exponen solo con `@property`.
  - Herencia: `Persona → Lector → LectorAdulto / LectorMenor`; `Cuenta → CuentaBibliotecario →
    CuentaAdministrador` y `Cuenta → CuentaLector`.
  - Polimorfismo: `dias_prestamo()` (14/7), `contacto_aviso()` (el menor avisa al apoderado) y
    `permisos()` de cada rol; `PostgresRepositorio` y `MemoriaRepositorio` cumplen la misma interfaz.
- **Programación funcional**, en `backend/biblioves/reportes.py`: indicadores con funciones puras,
  `map`, `filter`, `reduce` y `lambda`.

## Estructura del monorepo

```
biblioves/
├── backend/                 # Python · FastAPI
│   ├── biblioves/
│   │   ├── modelos.py       # Clases del dominio (POO): personas, libros, préstamos y cuentas
│   │   ├── biblioteca.py    # Reglas de negocio: préstamo, devolución, cuentas y portadas
│   │   ├── reportes.py      # Indicadores (programación funcional)
│   │   ├── repositorio.py   # Repositorio abstracto + PostgreSQL + memoria
│   │   ├── seguridad.py     # Hash de contraseñas y token de sesión
│   │   ├── portadas.py      # Búsqueda de portadas en Open Library
│   │   ├── conexion.py      # Lee DATABASE_URL, elige PostgreSQL o modo demo, crea el admin
│   │   ├── esquemas.py      # Contrato JSON de la API (Pydantic)
│   │   ├── api.py           # Rutas REST protegidas por rol (FastAPI)
│   │   └── datos_demo.py    # Catálogo, lectores, préstamos y cuentas de ejemplo
│   └── tests/               # pytest: dominio, reglas, cuentas, portadas, API y PostgreSQL
├── frontend/                # React + Vite + TypeScript + Tailwind
│   └── src/
│       ├── pages/           # Inicio, login, Mi cuenta y las pantallas del personal
│       ├── components/      # Estante, portada, cabecera, barra lateral y shadcn/ui
│       └── lib/             # Cliente de la API, sesión y consultas (TanStack Query)
├── db/schema.sql            # Modelo físico de PostgreSQL
├── docs/arquitectura.md     # Capas, UML, modelo relacional, flujo, API y pruebas
├── Dockerfile               # Compila el frontend y lo sirve junto con la API
└── docker-compose.yml       # PostgreSQL + aplicación
```

La arquitectura, el diagrama UML, el modelo relacional, el flujo y la lista de rutas de la API están
en [`docs/arquitectura.md`](docs/arquitectura.md).

## Puesta en marcha con Docker (recomendado)

Requisitos: [Docker Desktop](https://www.docker.com/products/docker-desktop/) (o Docker Engine con
Compose).

```bash
cp .env.example .env          # cambia POSTGRES_PASSWORD (y la misma clave en DATABASE_URL)
docker compose up -d --build
```

- Aplicación: <http://localhost:8000>
- Documentación de la API (Swagger): <http://localhost:8000/docs>

La primera vez Docker crea las tablas con `db/schema.sql` y, con `SEMBRAR_DEMO=true`, carga el
catálogo, los préstamos y las cuentas de ejemplo. Al arrancar busca las portadas que falten.
Los datos se guardan en el volumen `pgdata`.

```bash
docker compose logs -f app    # ver el log
docker compose down           # detener (los datos se conservan)
docker compose down -v        # detener y borrar la base
```

Si el puerto 5432 ya está ocupado en tu PC, cambia `DB_PORT` en `.env` (por ejemplo `5433`) y
usa ese mismo puerto en `DATABASE_URL`.

### Variables de `.env`

| Variable | Para qué |
|---|---|
| `POSTGRES_PASSWORD` | Contraseña de la base (la misma en `DATABASE_URL`) |
| `DATABASE_URL` | Conexión para el backend fuera de Docker; sin ella, modo demo en memoria |
| `SEMBRAR_DEMO` | `true` carga datos y cuentas de ejemplo si la base está vacía |
| `ADMIN_USUARIO`, `ADMIN_CLAVE` | Primer administrador, si la base no tiene cuentas |
| `BIBLIOVES_SECRETO` | Firma de las sesiones; sin ella se cierran al reiniciar |
| `PORTADAS` | `false` no busca portadas al arrancar |
| `APP_PORT`, `DB_PORT` | Puertos de la aplicación y de PostgreSQL |

## Portadas

Se guardan en la columna `libros.portada` y se buscan una sola vez por libro (solo se envía el título
y el apellido del autor). A mano: `python -m biblioves.portadas` desde `backend/`. Si una edición no
es la correcta, en **Catálogo** (`/app/catalog`) se hace clic en la portada y se pega otro enlace, o
se busca de nuevo. Sin portada, se muestra una portada tipográfica.

## Desarrollo

```bash
docker compose up -d db                         # PostgreSQL

source .venv/bin/activate                       # Windows: .venv\Scripts\activate
cd backend
pip install -r requirements-dev.txt
uvicorn biblioves.api:app --reload              # API en :8000

cd frontend
pnpm install
pnpm dev                                        # interfaz en :5173 (reenvía /api al backend)
```

## Pruebas

```bash
source .venv/bin/activate                       # o usa ../.venv/bin/python
cd backend
python -m pytest -v                             # dominio, reglas, cuentas, portadas y API
```

Las pruebas de portadas simulan la red: no necesitan internet. `tests/test_postgres.py` prueba el
ciclo completo contra PostgreSQL real y **vacía las tablas** de la base que recibe, así que usa una
base temporal aparte, nunca la real:

```bash
docker run -d --rm --name biblioves-test-pg -e POSTGRES_USER=biblioves -e POSTGRES_PASSWORD=test \
  -e POSTGRES_DB=biblioves -p 127.0.0.1:55432:5432 \
  -v "$PWD/../db/schema.sql:/docker-entrypoint-initdb.d/01.sql:ro" postgres:17-alpine
TEST_DATABASE_URL=postgresql://biblioves:test@127.0.0.1:55432/biblioves python -m pytest -v
docker stop biblioves-test-pg
```

## Publicar en un servidor

1. Instala Docker en el servidor y clona el repositorio.
2. Crea `.env` con una contraseña larga en `POSTGRES_PASSWORD`, `SEMBRAR_DEMO=false`, `ADMIN_CLAVE`
   y `BIBLIOVES_SECRETO` (`python -c "import secrets; print(secrets.token_hex(32))"`).
3. `docker compose up -d --build`.
4. Pon un proxy con HTTPS delante del puerto `APP_PORT` (Caddy, Nginx o Cloudflare Tunnel).
   PostgreSQL solo escucha en `127.0.0.1` del servidor: no queda expuesto a Internet.

Sin cuentas de prueba, solo el administrador entra y crea las demás desde `/app/accounts`.

## Datos de ejemplo

El modo demo y `SEMBRAR_DEMO=true` cargan 15 libros de literatura peruana y universal, 7 lectores
(adultos y menores con apoderado), 19 préstamos (dos de ellos vencidos, para mostrar los
recordatorios) y 4 cuentas de prueba. Los DNI y teléfonos son ficticios.
