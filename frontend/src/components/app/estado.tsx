import type { ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'
import type { EstadoLibro, Prestamo, TipoLector } from '@/lib/api'
import { cn } from '@/lib/utils'

export function EstadoLibroBadge({ estado }: { estado: EstadoLibro }) {
  const libre = estado === 'DISPONIBLE'
  return (
    <span className="inline-flex items-center gap-2 text-sm">
      <span className={cn('size-2 rounded-full', libre ? 'bg-primary' : 'bg-warm')} aria-hidden />
      <span className={libre ? 'text-foreground' : 'text-muted-foreground'}>{libre ? 'Disponible' : 'Prestado'}</span>
    </span>
  )
}

export function TipoLectorBadge({ tipo }: { tipo: TipoLector }) {
  return <span className="text-sm text-muted-foreground">{tipo === 'MENOR' ? 'Menor · 7 días' : 'Adulto · 14 días'}</span>
}

export function Vacio({ icon: Icon, titulo, children, className }: { icon: LucideIcon; titulo: string; children?: ReactNode; className?: string }) {
  return (
    <div className={cn('flex flex-col items-center justify-center gap-3 px-6 py-14 text-center', className)}>
      <Icon className="size-7 text-muted-foreground" aria-hidden />
      <p className="font-heading text-lg font-medium">{titulo}</p>
      {children && <p className="max-w-sm text-muted-foreground">{children}</p>}
    </div>
  )
}

export function Iniciales({ nombre, className }: { nombre: string; className?: string }) {
  const ini = nombre.split(/\s+/).slice(0, 2).map((p) => p[0]).join('').toUpperCase()
  return (
    <span className={cn('inline-flex size-9 shrink-0 items-center justify-center rounded-full bg-secondary text-xs font-semibold', className)} aria-hidden>
      {ini}
    </span>
  )
}

export function EstadoPrestamo({ p }: { p: Pick<Prestamo, 'activo' | 'vencido' | 'dias_retraso'> }) {
  const [texto, tono] = p.activo
    ? p.vencido ? [`Vencido hace ${p.dias_retraso} d`, 'text-destructive'] : ['En curso', 'text-warm']
    : p.dias_retraso > 0 ? [`Devuelto ${p.dias_retraso} d tarde`, 'text-destructive'] : ['Devuelto a tiempo', 'text-primary']
  return <span className={cn('shrink-0 text-sm font-medium', tono)}>{texto}</span>
}
