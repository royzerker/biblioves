import type { ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import type { EstadoLibro, TipoLector } from '@/lib/api'
import { cn } from '@/lib/utils'

export function EstadoLibroBadge({ estado }: { estado: EstadoLibro }) {
  return estado === 'DISPONIBLE'
    ? <Badge className="bg-emerald-500/12 text-emerald-300">Disponible</Badge>
    : <Badge className="bg-amber-500/12 text-amber-300">Prestado</Badge>
}

export function TipoLectorBadge({ tipo }: { tipo: TipoLector }) {
  return tipo === 'MENOR'
    ? <Badge variant="outline" className="border-sky-500/30 text-sky-300">Menor · 7 días</Badge>
    : <Badge variant="outline">Adulto · 14 días</Badge>
}

/** Mensaje centrado cuando una lista no tiene filas. */
export function Vacio({ icon: Icon, titulo, children, className }: { icon: LucideIcon; titulo: string; children?: ReactNode; className?: string }) {
  return (
    <div className={cn('flex flex-col items-center justify-center gap-2 px-6 py-12 text-center', className)}>
      <div className="flex size-11 items-center justify-center rounded-2xl bg-muted text-muted-foreground">
        <Icon className="size-5" aria-hidden />
      </div>
      <p className="font-medium">{titulo}</p>
      {children && <p className="max-w-sm text-sm text-muted-foreground">{children}</p>}
    </div>
  )
}

/** Avatar con iniciales del lector. */
export function Iniciales({ nombre, className }: { nombre: string; className?: string }) {
  const ini = nombre.split(/\s+/).slice(0, 2).map((p) => p[0]).join('').toUpperCase()
  return (
    <span className={cn('inline-flex size-8 shrink-0 items-center justify-center rounded-full bg-secondary text-xs font-semibold', className)} aria-hidden>
      {ini}
    </span>
  )
}
