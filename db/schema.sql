-- BiblioVES (PostgreSQL 17): Docker lo ejecuta al crear el volumen; a mano: psql -f db/schema.sql

CREATE TABLE IF NOT EXISTS lectores (
  dni         VARCHAR(8)   PRIMARY KEY CHECK (dni ~ '^[0-9]{8}$'),
  nombre      VARCHAR(100) NOT NULL,
  telefono    VARCHAR(15),
  tipo        VARCHAR(10)  NOT NULL CHECK (tipo IN ('ADULTO', 'MENOR')),
  apoderado   VARCHAR(100),
  creado_en   TIMESTAMPTZ  NOT NULL DEFAULT now(),
  -- Un menor siempre tiene apoderado (a quien se envía el recordatorio)
  CONSTRAINT menor_con_apoderado CHECK (tipo = 'ADULTO' OR apoderado IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS libros (
  codigo      VARCHAR(10)  PRIMARY KEY,
  titulo      VARCHAR(150) NOT NULL,
  autor       VARCHAR(100),
  genero      VARCHAR(50),
  estado      VARCHAR(12)  NOT NULL DEFAULT 'DISPONIBLE'
              CHECK (estado IN ('DISPONIBLE', 'PRESTADO')),
  portada     VARCHAR(300),
  creado_en   TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS prestamos (
  id               SERIAL       PRIMARY KEY,
  dni_lector       VARCHAR(8)   NOT NULL REFERENCES lectores(dni),
  codigo_libro     VARCHAR(10)  NOT NULL REFERENCES libros(codigo),
  fecha_prestamo   DATE         NOT NULL DEFAULT CURRENT_DATE,
  fecha_limite     DATE         NOT NULL,
  fecha_devolucion DATE,
  CONSTRAINT limite_valido     CHECK (fecha_limite > fecha_prestamo),
  CONSTRAINT devolucion_valida CHECK (fecha_devolucion IS NULL OR fecha_devolucion >= fecha_prestamo)
);

-- Solo se guarda el hash de la contraseña (PBKDF2-SHA256).
CREATE TABLE IF NOT EXISTS cuentas (
  usuario     VARCHAR(30)  PRIMARY KEY CHECK (usuario ~ '^[a-z0-9._-]{3,30}$'),
  nombre      VARCHAR(100) NOT NULL,
  rol         VARCHAR(15)  NOT NULL CHECK (rol IN ('ADMIN', 'BIBLIOTECARIO', 'LECTOR')),
  clave_hash  VARCHAR(200) NOT NULL,
  dni_lector  VARCHAR(8)   REFERENCES lectores(dni),
  creado_en   TIMESTAMPTZ  NOT NULL DEFAULT now(),
  CONSTRAINT lector_con_dni CHECK (rol <> 'LECTOR' OR dni_lector IS NOT NULL)
);

-- Un libro no puede tener dos préstamos activos a la vez (refuerza la regla en la BD)
CREATE UNIQUE INDEX IF NOT EXISTS un_prestamo_activo_por_libro
  ON prestamos (codigo_libro) WHERE fecha_devolucion IS NULL;

CREATE INDEX IF NOT EXISTS prestamos_por_lector ON prestamos (dni_lector);

-- Vista para consultar los vencidos directamente desde psql
CREATE OR REPLACE VIEW prestamos_vencidos AS
SELECT p.id, l.nombre AS lector, l.telefono, b.titulo AS libro,
       p.fecha_limite, CURRENT_DATE - p.fecha_limite AS dias_retraso
FROM prestamos p
JOIN lectores l ON l.dni = p.dni_lector
JOIN libros b   ON b.codigo = p.codigo_libro
WHERE p.fecha_devolucion IS NULL AND p.fecha_limite < CURRENT_DATE;
