import { useState } from 'react'
import type { Libro } from '@/lib/api'
import { cn } from '@/lib/utils'

// Sin imagen (o si falla), una portada tipográfica con el mismo verde del estante.
export function Portada({ libro, className, chica }: { libro: Pick<Libro, 'titulo' | 'autor' | 'portada' | 'estado'>; className?: string; chica?: boolean }) {
  const [fallo, setFallo] = useState(false)
  const prestado = libro.estado === 'PRESTADO'
  const base = cn('relative aspect-[2/3] overflow-hidden rounded-xl bg-secondary', prestado && 'opacity-55 grayscale', className)

  if (libro.portada && !fallo) {
    return (
      <div className={base}>
        <img src={libro.portada} alt={`Portada de ${libro.titulo}`} loading="lazy" decoding="async"
          onError={() => setFallo(true)} className="size-full object-cover" />
      </div>
    )
  }
  return (
    <div className={cn(base, 'flex flex-col justify-between bg-[color-mix(in_oklab,var(--primary)_30%,var(--card))]', chica ? 'p-1.5' : 'p-5')} aria-hidden>
      <span className={cn('font-heading leading-tight font-semibold text-foreground', chica ? 'line-clamp-3 text-[0.5rem]' : 'line-clamp-4 text-xl')}>{libro.titulo}</span>
      {!chica && <span className="text-sm text-foreground/70">{libro.autor}</span>}
    </div>
  )
}
