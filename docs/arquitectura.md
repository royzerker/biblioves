# Arquitectura de BiblioVES

BiblioVES es una **aplicación de escritorio** (Python + Tkinter) que guarda sus datos en
**Supabase**, un PostgreSQL gestionado en la nube con plan gratuito.

## 1. Arquitectura en capas

```mermaid
flowchart TB
    subgraph PC["PC de la biblioteca (Windows)"]
        UI["Capa de presentación<br/>app.py · Tkinter/ttk<br/>Catálogo · Préstamo · Devolución · Vencidos · Lectores · Indicadores"]
        BL["Capa de negocio<br/>biblioteca.py (reglas) · reportes.py (funcional)"]
        DOM["Modelo de dominio (POO)<br/>modelos.py: Persona, Lector, Libro, Prestamo, Notificador"]
        DAL["Capa de datos<br/>repositorio.py: Repositorio (abstracta)"]
        UI --> BL --> DAL
        BL --> DOM
        DAL --> DOM
    end
    DAL -- "SupabaseRepositorio<br/>HTTPS / API REST" --> DB[("Supabase<br/>PostgreSQL en la nube<br/>lectores · libros · prestamos")]
    DAL -. "MemoriaRepositorio<br/>(pruebas y modo demo)" .-> MEM[("Memoria")]
    UI -- "enlace wa.me" --> WA["WhatsApp<br/>recordatorio al lector"]
```

| Capa | Archivo | Responsabilidad |
|---|---|---|
| Presentación | `app.py` | Ventanas, formularios, tablas y gráficos. No contiene reglas de negocio. |
| Negocio | `biblioteca.py` | Valida y ejecuta el préstamo y la devolución. |
| Negocio (funcional) | `reportes.py` | Indicadores con funciones puras, `map`, `filter`, `reduce` y `lambda`. |
| Dominio | `modelos.py` | Clases del problema; aplican los cuatro pilares de la POO. |
| Datos | `repositorio.py` | Convierte filas ↔ objetos. Hay dos implementaciones de la misma interfaz. |
| Configuración | `conexion.py` | Lee `.env` y elige Supabase o el modo demo. |

**Decisiones de diseño**

- **Inyección de dependencias:** `Biblioteca(repo)` recibe el repositorio. La misma lógica se ejecuta
  contra Supabase en producción y contra memoria en las pruebas, sin cambiar código.
- **Polimorfismo en la capa de datos:** `SupabaseRepositorio` y `MemoriaRepositorio` cumplen el mismo
  contrato abstracto `Repositorio`.
- **Defensa en profundidad:** las reglas viven en Python y también en la base de datos. Hay
  restricciones `CHECK` y un índice único parcial que impide dos préstamos activos del mismo libro.
- **Seguridad:** RLS activo en todas las tablas. La clave secreta solo existe en el `.env` local de la
  PC de la biblioteca y nunca se sube al repositorio.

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
    class SupabaseRepositorio
    class MemoriaRepositorio
    class Biblioteca {
        +repo: Repositorio
        +registrar_prestamo(dni, codigo) Prestamo
        +registrar_devolucion(codigo) Prestamo
        +listar_vencidos() list
        +registrar_lector(...) Lector
        +registrar_libro(...) Libro
    }

    Persona <|-- Bibliotecario
    Persona <|-- Lector
    Lector <|-- LectorAdulto
    Lector <|-- LectorMenor
    Prestamo "*" --> "1" Lector
    Prestamo "*" --> "1" Libro
    Repositorio <|.. SupabaseRepositorio
    Repositorio <|.. MemoriaRepositorio
    Biblioteca --> Repositorio
    Biblioteca ..> Prestamo : crea
    Notificador ..> Prestamo : usa
```

## 3. Modelo relacional (físico)

```mermaid
erDiagram
    LECTORES ||--o{ PRESTAMOS : "solicita"
    LIBROS   ||--o{ PRESTAMOS : "se presta en"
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
    G --> H[(Guardar en Supabase<br/>libro → PRESTADO)]
    H --> I[Mostrar comprobante]
    I --> J[Enviar recordatorio por WhatsApp]
    J --> Z
```

## 5. Pruebas

`pytest` ejecuta 23 pruebas automáticas que no necesitan internet, porque usan `MemoriaRepositorio`:

| Archivo | Qué verifica |
|---|---|
| `tests/test_modelos.py` | Abstracción (no instanciar ABC), encapsulamiento (DNI solo lectura), herencia, polimorfismo (14/7 días), vencimiento y retraso, enlace de WhatsApp al apoderado. |
| `tests/test_biblioteca.py` | Reglas: no prestar un libro ocupado, bloquear lector con vencido, devolución, vencidos, altas duplicadas, búsqueda e indicadores funcionales (funciones puras). |
| `tests/test_datos_demo.py` | Coherencia de los datos de ejemplo. |
