// Tipos espejo de backend/biblioves/esquemas.py.

export type EstadoLibro = 'DISPONIBLE' | 'PRESTADO'
export type TipoLector = 'ADULTO' | 'MENOR'

export interface Libro {
  codigo: string
  titulo: string
  autor: string
  genero: string
  estado: EstadoLibro
  portada: string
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

export type Rol = 'ADMIN' | 'BIBLIOTECARIO' | 'LECTOR'
export interface Cuenta { usuario: string; nombre: string; rol: Rol; dni: string }
export interface Sesion { token: string; cuenta: Cuenta }
export interface CuentaNueva { rol: Rol; usuario: string; nombre: string; clave: string; dni: string }
export interface Destacado { titulo: string; veces: number }

export interface LibroNuevo { codigo: string; titulo: string; autor: string; genero: string }
export interface LectorNuevo { dni: string; nombre: string; telefono: string; menor: boolean; apoderado: string }

export class ApiError extends Error {
  status: number
  constructor(mensaje: string, status: number) {
    super(mensaje)
    this.status = status
  }
}

let token: string | null = null
let alExpirar: () => void = () => {}
export const configurarSesion = (t: string | null, expirar?: () => void) => {
  token = t
  if (expirar) alExpirar = expirar
}

async function pedir<T>(ruta: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`/api${ruta}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...init?.headers },
  })
  if (r.status === 401 && token) alExpirar()
  if (!r.ok) {
    const cuerpo = await r.json().catch(() => null)
    const detalle = cuerpo?.detail
    const mensaje = Array.isArray(detalle)
      ? detalle.map((d: { loc: string[]; msg: string }) => `${d.loc.at(-1)}: ${d.msg}`).join(' · ')
      : detalle ?? `Error ${r.status}`
    throw new ApiError(mensaje, r.status)
  }
  return r.json() as Promise<T>
}

const post = <T>(ruta: string, datos: unknown) => pedir<T>(ruta, { method: 'POST', body: JSON.stringify(datos) })

const ESTADOS = { todos: 'all', activos: 'active', vencidos: 'overdue' } as const

export const api = {
  ingresar: (usuario: string, clave: string) => post<Sesion>('/session', { usuario, clave }),
  sesion: () => pedir<Cuenta>('/session'),
  misPrestamos: () => pedir<Prestamo[]>('/me/loans'),
  cuentas: () => pedir<Cuenta[]>('/accounts'),
  crearCuenta: (d: CuentaNueva) => post<Cuenta>('/accounts', d),
  destacados: () => pedir<Destacado[]>('/books/featured'),
  libros: (q = '') => pedir<Libro[]>(`/books?q=${encodeURIComponent(q)}`),
  crearLibro: (d: LibroNuevo) => post<Libro>('/books', d),
  cambiarPortada: (codigo: string, portada: string) =>
    pedir<Libro>(`/books/${codigo}/cover`, { method: 'PATCH', body: JSON.stringify({ portada }) }),
  lectores: () => pedir<Lector[]>('/readers'),
  crearLector: (d: LectorNuevo) => post<Lector>('/readers', d),
  prestamosDe: (dni: string) => pedir<Prestamo[]>(`/readers/${dni}/loans`),
  prestamos: (estado: 'todos' | 'activos' | 'vencidos' = 'todos') => pedir<Prestamo[]>(`/loans?status=${ESTADOS[estado]}`),
  prestar: (dni: string, codigo: string) => post<Prestamo>('/loans', { dni, codigo }),
  devolver: (codigo: string) => post<Prestamo>('/returns', { codigo }),
  indicadores: () => pedir<Indicadores>('/stats'),
}
