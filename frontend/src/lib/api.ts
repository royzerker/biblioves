/** Cliente de la API FastAPI (mismo origen: /api). Tipos espejo de backend/biblioves/esquemas.py. */

export type EstadoLibro = 'DISPONIBLE' | 'PRESTADO'
export type TipoLector = 'ADULTO' | 'MENOR'

export interface Libro {
  codigo: string
  titulo: string
  autor: string
  genero: string
  estado: EstadoLibro
}

export interface Lector {
  dni: string
  nombre: string
  telefono: string
  tipo: TipoLector
  apoderado: string
  dias_prestamo: number
}

export interface Prestamo {
  id: number
  lector: Lector
  libro: Libro
  fecha_prestamo: string
  fecha_limite: string
  fecha_devolucion: string | null
  activo: boolean
  vencido: boolean
  dias_retraso: number
  whatsapp: string | null
}

export interface Conteo { nombre: string; cantidad: number }

export interface Indicadores {
  total: number
  activos: number
  vencidos: number
  a_tiempo: number
  retraso_promedio: number
  mas_prestados: Conteo[]
  por_genero: Conteo[]
  por_tipo_lector: Conteo[]
}

export interface Estado { repositorio: string; base_de_datos: boolean; libros: number; lectores: number }

export interface LibroNuevo { codigo: string; titulo: string; autor: string; genero: string }
export interface LectorNuevo { dni: string; nombre: string; telefono: string; menor: boolean; apoderado: string }

/** Error con el mensaje de la regla de negocio que devolvió la API. */
export class ApiError extends Error {}

async function pedir<T>(ruta: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`/api${ruta}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!r.ok) {
    const cuerpo = await r.json().catch(() => null)
    const detalle = cuerpo?.detail
    // 422 de FastAPI: lista de campos inválidos
    const mensaje = Array.isArray(detalle)
      ? detalle.map((d: { loc: string[]; msg: string }) => `${d.loc.at(-1)}: ${d.msg}`).join(' · ')
      : detalle ?? `Error ${r.status}`
    throw new ApiError(mensaje)
  }
  return r.json() as Promise<T>
}

const post = <T>(ruta: string, datos: unknown) => pedir<T>(ruta, { method: 'POST', body: JSON.stringify(datos) })

export const api = {
  estado: () => pedir<Estado>('/estado'),
  libros: (q = '') => pedir<Libro[]>(`/libros?q=${encodeURIComponent(q)}`),
  crearLibro: (d: LibroNuevo) => post<Libro>('/libros', d),
  lectores: () => pedir<Lector[]>('/lectores'),
  crearLector: (d: LectorNuevo) => post<Lector>('/lectores', d),
  prestamosDe: (dni: string) => pedir<Prestamo[]>(`/lectores/${dni}/prestamos`),
  prestamos: (estado: 'todos' | 'activos' | 'vencidos' = 'todos') => pedir<Prestamo[]>(`/prestamos?estado=${estado}`),
  prestar: (dni: string, codigo: string) => post<Prestamo>('/prestamos', { dni, codigo }),
  devolver: (codigo: string) => post<Prestamo>('/devoluciones', { codigo }),
  indicadores: () => pedir<Indicadores>('/indicadores'),
}
