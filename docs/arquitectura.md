# Arquitectura de BiblioVES

BiblioVES tiene un catálogo público para los vecinos y un panel para el personal, con inicio de
sesión por roles. La interfaz es una aplicación web en React; la
lógica es Python orientado a objetos expuesto con **FastAPI**, y los datos viven en **PostgreSQL**
dentro de **Docker**. Las portadas vienen de Open Library.

## 1. Arquitectura en capas

```mermaid
flowchart LR
    subgraph PC["Navegador"]
        direction TB
        UI["<b>Presentación</b><br/>frontend/ · React + Vite + TS<br/>Tailwind · TanStack Query"]
    end
    subgraph SRV["Servidor (docker compose)"]
        direction TB
        API["<b>API REST</b><br/>api.py · FastAPI · roles<br/>esquemas.py · Pydantic"]
        SEG["<b>Seguridad</b><br/>seguridad.py<br/>PBKDF2 · token HMAC"]
        BL["<b>Negocio</b><br/>biblioteca.py · reglas<br/>reportes.py · funcional"]
        DOM["<b>Dominio (POO)</b><br/>modelos.py<br/>Persona · Lector · Libro<br/>Prestamo · Notificador · Cuenta"]
        DAL["<b>Datos</b><br/>repositorio.py<br/>PostgresRepositorio · MemoriaRepositorio"]
        DB[("<b>PostgreSQL 17</b><br/>lectores · libros · prestamos · cuentas")]
        API --> SEG
        API --> BL --> DOM
        BL --> DAL --> DB
        DAL --> DOM
    end
    UI -- "HTTP · JSON /api" --> API
    UI -- "enlace wa.me" --> WA["<b>WhatsApp</b><br/>recordatorio al lector"]
    BL -- "portadas.py" --> OL["<b>Open Library</b><br/>portadas de libros"]
```

| Capa | Archivo | Responsabilidad |
|---|---|---|
| Presentación | `frontend/src/pages/*.tsx` | Pantallas, formularios, tablas y gráficos. No contiene reglas de negocio. |
| API | `backend/biblioves/api.py` | Rutas REST protegidas por rol; convierte `ValueError` de las reglas en respuestas 400. |
| Seguridad | `backend/biblioves/seguridad.py` | Hash PBKDF2 de contraseñas y token de sesión firmado con HMAC. |
| Portadas | `backend/biblioves/portadas.py` | Busca la portada de cada libro en Open Library; sin red, no falla. |
| Contrato | `backend/biblioves/esquemas.py` | Formato JSON de entrada y salida (Pydantic), separado de las clases. |
| Negocio | `backend/biblioves/biblioteca.py` | Préstamo, devolución, cuentas (autenticar y registrar) y portadas. |
| Negocio (funcional) | `backend/biblioves/reportes.py` | Indicadores con funciones puras, `map`, `filter`, `reduce` y `lambda`. |
| Dominio | `backend/biblioves/modelos.py` | Clases del problema; aplican los cuatro pilares de la POO. |
| Datos | `backend/biblioves/repositorio.py` | Convierte filas ↔ objetos. Dos implementaciones de la misma interfaz. |
| Configuración | `backend/biblioves/conexion.py` | Lee `DATABASE_URL`, elige PostgreSQL o el modo demo y crea el primer administrador. |
| Base de datos | `db/schema.sql` | Tablas, restricciones, índices y vista de vencidos. |

**Decisiones de diseño**

- **Inyección de dependencias:** `Biblioteca(repo)` recibe el repositorio. La misma lógica corre
  contra PostgreSQL en producción y contra memoria en las pruebas, sin cambiar código.
- **Polimorfismo en la capa de datos:** `PostgresRepositorio` y `MemoriaRepositorio` cumplen el mismo
  contrato abstracto `Repositorio`.
- **API delgada:** FastAPI solo traduce JSON ↔ objetos; las reglas siguen en `Biblioteca`.
- **Defensa en profundidad:** las reglas viven en Python y también en la base de datos: restricciones
  `CHECK` y un índice único parcial que impide dos préstamos activos del mismo libro.
- **Seguridad:** la base solo escucha en `127.0.0.1` del servidor; la contraseña está en `.env`,
  que nunca se sube al repositorio. Las consultas usan parámetros (`%s`), sin concatenar SQL.
  Las contraseñas de las cuentas se guardan como hash PBKDF2-SHA256 y las rutas del personal piden
  un token firmado: sin sesión responden 401 y con un rol sin permiso 403.
- **Zona horaria:** los contenedores usan `America/Lima`, así la fecha del préstamo es la de Perú.

## 2. Diagrama de clases (UML)

```mermaid
classDiagram
    class Persona {
        <<abstract>>
        #_dni: str
        #_nombre: str
        #_telefono: str
        +dni() str
        +nombre() str
        +telefono() str
        +descripcion()* str
    }
    class Bibliotecario {
        +turno: str
        +descripcion() str
    }
    class Lector {
        <<abstract>>
        +TIPO: str
        +dias_prestamo()* int
        +contacto_aviso() str
        +descripcion() str
    }
    class LectorAdulto {
        +dias_prestamo() int = 14
    }
    class LectorMenor {
        +apoderado: str
        +dias_prestamo() int = 7
        +contacto_aviso() str
    }
    class Libro {
        +codigo: str
        +titulo: str
        +autor: str
        +genero: str
        +estado: str
        +esta_disponible() bool
        +prestar()
        +devolver()
    }
    class Prestamo {
        +id: int
        +fecha_prestamo: date
        +fecha_limite: date
        +fecha_devolucion: date
        +esta_activo() bool
        +esta_vencido(hoy) bool
        +dias_retraso(hoy) int
        +devuelto_a_tiempo() bool
    }
    class Notificador {
        +mensaje(prestamo)$ str
        +enlace_recordatorio(prestamo)$ str
    }
    class Repositorio {
        <<abstract>>
        +obtener_lector(dni)
        +obtener_libro(codigo)
        +listar_prestamos()
        +guardar_prestamo(p)
        +marcar_devuelto(p)
        +actualizar_estado_libro(l)
    }
    class PostgresRepositorio
    class MemoriaRepositorio
    class Cuenta {
        <<abstract>>
        #_usuario: str
        #_clave_hash: str
        +nombre: str
        +dni: str
        +permisos()* set
        +puede(accion) bool
    }
    class CuentaLector {
        +permisos() set
    }
    class CuentaBibliotecario {
        +permisos() set
    }
    class CuentaAdministrador {
        +permisos() set
    }
    class Biblioteca {
        +repo: Repositorio
        +registrar_prestamo(dni, codigo) Prestamo
        +registrar_devolucion(codigo) Prestamo
        +listar_vencidos() list
        +registrar_lector(...) Lector
        +registrar_libro(...) Libro
        +cambiar_portada(codigo, url) Libro
        +autenticar(usuario, clave) Cuenta
        +registrar_cuenta(...) Cuenta
    }

    Persona <|-- Bibliotecario
    Persona <|-- Lector
    Lector <|-- LectorAdulto
    Lector <|-- LectorMenor
    Prestamo "*" --> "1" Lector
    Prestamo "*" --> "1" Libro
    Repositorio <|.. PostgresRepositorio
    Repositorio <|.. MemoriaRepositorio
    Biblioteca --> Repositorio
    Biblioteca ..> Prestamo : crea
    Notificador ..> Prestamo : usa
    Cuenta <|-- CuentaLector
    Cuenta <|-- CuentaBibliotecario
    CuentaBibliotecario <|-- CuentaAdministrador
    Biblioteca ..> Cuenta : autentica
```

## 3. Modelo relacional (físico)

```mermaid
erDiagram
    LECTORES ||--o{ PRESTAMOS : "solicita"
    LIBROS   ||--o{ PRESTAMOS : "se presta en"
    LECTORES ||--o| CUENTAS : "ingresa con"
    LECTORES {
        varchar dni PK "8 dígitos"
        varchar nombre
        varchar telefono
        varchar tipo "ADULTO | MENOR"
        varchar apoderado "obligatorio si MENOR"
    }
    LIBROS {
        varchar codigo PK
        varchar titulo
        varchar autor
        varchar genero
        varchar estado "DISPONIBLE | PRESTADO"
        varchar portada "URL de Open Library"
    }
    CUENTAS {
        varchar usuario PK
        varchar nombre
        varchar rol "ADMIN | BIBLIOTECARIO | LECTOR"
        varchar clave_hash "PBKDF2"
        varchar dni_lector FK "obligatorio si LECTOR"
    }
    PRESTAMOS {
        serial id PK
        varchar dni_lector FK
        varchar codigo_libro FK
        date fecha_prestamo
        date fecha_limite
        date fecha_devolucion "NULL = activo"
    }
```

El script completo está en [`db/schema.sql`](../db/schema.sql).

## 4. Flujo del préstamo automatizado

```mermaid
flowchart TD
    A([Lector llega con un libro]) --> B[Bibliotecaria ingresa DNI]
    B --> C{¿Lector registrado?}
    C -- No --> C1[Registrar lector<br/>adulto o menor con apoderado] --> B
    C -- Sí --> D{¿Tiene préstamo vencido?}
    D -- Sí --> D1[Bloquear préstamo<br/>y mostrar el libro pendiente] --> Z([Fin])
    D -- No --> E[Ingresa código del libro]
    E --> F{¿Libro disponible?}
    F -- No --> F1[Avisar: ya está prestado] --> Z
    F -- Sí --> G[Crear préstamo<br/>fecha límite = hoy + 14 o 7 días]
    G --> H[(Guardar en PostgreSQL<br/>libro → PRESTADO)]
    H --> I[Mostrar comprobante]
    I --> J[Enviar recordatorio por WhatsApp]
    J --> Z
```

## 5. API REST

Documentación interactiva (Swagger) en `/docs` con el backend en marcha.

| Método | Ruta | Uso |
|---|---|---|
| POST | `/api/session` | Iniciar sesión `{usuario, clave}` → token. Público. |
| GET | `/api/session` | Cuenta de la sesión actual. |
| GET | `/api/me/loans` | Préstamos del lector que inició sesión. Lector. |
| GET / POST | `/api/accounts` | Listar / crear cuentas. Administrador. |
| GET | `/api/status` | Repositorio activo (PostgreSQL o demo) y totales. Público. |
| GET / POST | `/api/books?q=` | Buscar en el catálogo (público) / agregar un libro (busca su portada). |
| GET | `/api/books/featured` | Títulos más pedidos. Público. |
| PATCH | `/api/books/{codigo}/cover` | Cambiar la portada (vacía = buscar otra vez en Open Library). |
| GET / POST | `/api/readers` | Listar / registrar lector (menor con apoderado). |
| GET | `/api/readers/{dni}/loans` | Historial de un lector. |
| GET | `/api/loans?status=all\|active\|overdue` | Préstamos con su enlace de WhatsApp. |
| POST | `/api/loans` | Registrar préstamo `{dni, codigo}`. |
| POST | `/api/returns` | Registrar devolución `{codigo}`. |
| GET | `/api/stats` | Resumen, más prestados, por género y por tipo de lector. |

Las demás rutas son del mostrador (administrador o bibliotecario) y piden `Authorization: Bearer <token>`:
sin sesión responden **401** y con un rol sin permiso **403**.

Una regla incumplida (libro ocupado, lector con vencido, DNI duplicado…) responde **400** con el
motivo en `detail`; un dato con formato inválido responde **422**.

## 6. Pruebas

`pytest` (desde `backend/`) ejecuta las pruebas automáticas; casi todas usan `MemoriaRepositorio`
y no necesitan base de datos:

| Archivo | Qué verifica |
|---|---|
| `tests/test_modelos.py` | Abstracción (no instanciar ABC), encapsulamiento (DNI solo lectura), herencia, polimorfismo (14/7 días), vencimiento y retraso, enlace de WhatsApp al apoderado. |
| `tests/test_biblioteca.py` | Reglas: no prestar un libro ocupado, bloquear lector con vencido, devolución, vencidos, altas duplicadas, búsqueda e indicadores funcionales (funciones puras). |
| `tests/test_datos_demo.py` | Coherencia de los datos de ejemplo. |
| `tests/test_cuentas.py` | Roles: cuenta abstracta, permisos polimórficos, hash de contraseña, token firmado y con vencimiento. |
| `tests/test_portadas.py` | Elección de la portada en Open Library y fallo de red sin errores (con la red simulada). |
| `tests/test_api.py` | Rutas de la API: préstamo y devolución, errores 400/422, vencidos, indicadores, 401/403 por rol y cambio de portada. |
| `tests/test_postgres.py` | Integración con PostgreSQL real (se ejecuta si existe `TEST_DATABASE_URL`). |
