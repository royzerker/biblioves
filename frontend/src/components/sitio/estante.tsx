import type { Libro } from '@/lib/api'
import { cn } from '@/lib/utils'

const TONOS = [22, 34, 48, 62, 78]

function semilla(texto: string) {
  let h = 0
  for (const c of texto) h = (h * 31 + c.charCodeAt(0)) >>> 0
  return h
}

// Cada libro es un lomo; un libro prestado deja su hueco en el estante.
export function Estante({ libros, onElegir }: { libros: Libro[]; onElegir: (codigo: string) => void }) {
  return (
    <div className="relative">
      <div className="flex items-end gap-1.5 overflow-x-auto px-1 pt-6 [scrollbar-width:none]">
        {libros.map((b) => {
          const s = semilla(b.codigo)
          const libre = b.estado === 'DISPONIBLE'
          const alto = 200 + Math.min(b.titulo.length, 34) * 3 + (s % 36)
          const grosor = 4 + (s % 4)
          const tono = TONOS[s % TONOS.length]
          return (
            <button
              key={b.codigo}
              onClick={() => onElegir(b.codigo)}
              title={`${b.titulo} · ${libre ? 'disponible' : 'prestado'}`}
              style={{
                height: alto,
                flex: `${grosor} 1 0`,
                background: libre ? `color-mix(in oklab, var(--primary) ${tono}%, var(--card))` : undefined,
              }}
              className={cn(
                'group relative max-w-24 min-w-9 rounded-t-md rounded-b-sm transition-transform duration-300 ease-out focus-visible:-translate-y-2 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none',
                libre ? 'hover:-translate-y-2' : 'border-2 border-dashed border-input bg-transparent',
              )}
            >
              <span
                className={cn(
                  'absolute inset-x-0 top-3 bottom-3 mx-auto overflow-hidden text-ellipsis whitespace-nowrap font-heading text-[0.85rem] font-medium tracking-tight [writing-mode:vertical-rl] rotate-180',
                  !libre ? 'text-muted-foreground/60' : tono < 45 ? 'text-foreground/85' : 'text-[#04150d]/80',
                )}
              >
                {b.titulo}
              </span>
            </button>
          )
        })}
      </div>
      <div className="h-3 rounded-sm bg-secondary" aria-hidden />
    </div>
  )
}
