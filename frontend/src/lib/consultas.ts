import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { api, type CuentaNueva, type LectorNuevo, type LibroNuevo } from './api'

export const useDestacados = () => useQuery({ queryKey: ['destacados'], queryFn: api.destacados })
export const useMisPrestamos = () => useQuery({ queryKey: ['mis-prestamos'], queryFn: api.misPrestamos })
export const useCuentas = () => useQuery({ queryKey: ['cuentas'], queryFn: api.cuentas })
export const useLibros = (q = '') => useQuery({ queryKey: ['libros', q], queryFn: () => api.libros(q) })
export const useLectores = () => useQuery({ queryKey: ['lectores'], queryFn: api.lectores })
export const usePrestamos = (estado: 'todos' | 'activos' | 'vencidos' = 'todos') =>
  useQuery({ queryKey: ['prestamos', estado], queryFn: () => api.prestamos(estado) })
export const usePrestamosDe = (dni: string | null) =>
  useQuery({ queryKey: ['prestamos', 'lector', dni], queryFn: () => api.prestamosDe(dni!), enabled: !!dni })
export const useIndicadores = () => useQuery({ queryKey: ['indicadores'], queryFn: api.indicadores })

// Toda escritura refresca todas las consultas: los datos están enlazados entre sí.
function useOperacion<A, R>(fn: (a: A) => Promise<R>, exito: (r: R) => string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: fn,
    onSuccess: (r) => {
      toast.success(exito(r))
      qc.invalidateQueries()
    },
    onError: (e) => toast.error(e.message),
  })
}

export const usePrestar = () =>
  useOperacion((d: { dni: string; codigo: string }) => api.prestar(d.dni, d.codigo),
    (p) => `Préstamo registrado: “${p.libro.titulo}” para ${p.lector.nombre}`)

export const useDevolver = () =>
  useOperacion((codigo: string) => api.devolver(codigo),
    (p) => p.dias_retraso > 0
      ? `“${p.libro.titulo}” devuelto con ${p.dias_retraso} día(s) de retraso`
      : `“${p.libro.titulo}” devuelto a tiempo`)

export const useCrearLibro = () => useOperacion((d: LibroNuevo) => api.crearLibro(d), (l) => `Libro ${l.codigo} agregado al catálogo`)
export const useCrearLector = () => useOperacion((d: LectorNuevo) => api.crearLector(d), (l) => `Lector ${l.nombre} registrado`)
export const useCrearCuenta = () => useOperacion((d: CuentaNueva) => api.crearCuenta(d), (c) => `Cuenta ${c.usuario} creada`)
export const useCambiarPortada = () =>
  useOperacion((d: { codigo: string; portada: string }) => api.cambiarPortada(d.codigo, d.portada),
    (l) => (l.portada ? `Portada de “${l.titulo}” actualizada` : `No se encontró portada para “${l.titulo}”`))
