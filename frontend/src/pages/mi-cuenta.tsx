import { Link } from 'react-router-dom'
import { BookOpen, LogOut } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { EstadoPrestamo, Vacio } from '@/components/app/estado'
import { Barra } from '@/components/sitio/barra'
import { Marca } from '@/components/sitio/marca'
import { Portada } from '@/components/sitio/portada'
import { useMisPrestamos } from '@/lib/consultas'
import { fecha, plural } from '@/lib/format'
import { useSesion } from '@/lib/sesion'
import { cn } from '@/lib/utils'

function diasHasta(iso: string) {
  const [a, m, d] = iso.split('-').map(Number)
  const hoy = new Date()
  return Math.round((Date.UTC(a, m - 1, d) - Date.UTC(hoy.getFullYear(), hoy.getMonth(), hoy.getDate())) / 86_400_000)
}

export default function MiCuenta() {
  const { cuenta, salir } = useSesion()
  const { data, isLoading } = useMisPrestamos()
  const activos = data?.filter((p) => p.activo) ?? []
  const historial = data?.filter((p) => !p.activo) ?? []

  return (
    <div className="min-h-full">
      <Barra ancho="max-w-4xl">
        <Link to="/" aria-label="BiblioVES, inicio"><Marca /></Link>
        <Button variant="ghost" onClick={salir}><LogOut /> Salir</Button>
      </Barra>

      <main className="mx-auto max-w-4xl space-y-16 px-5 py-10 md:px-8 md:py-16">
        <div className="space-y-3">
          <h1 className="text-4xl font-semibold md:text-5xl">Hola, {cuenta?.nombre.split(' ')[0]}</h1>
          <p className="text-lg text-muted-foreground">
            {isLoading ? 'Revisando tus préstamos…'
              : activos.length ? `Tienes ${plural(activos.length, 'libro', 'libros')} en casa.` : 'No tienes libros prestados ahora.'}
          </p>
        </div>

        <section className="space-y-4">
          {isLoading && <Skeleton className="h-36 w-full" />}
          {!isLoading && activos.length === 0 && (
            <Vacio icon={BookOpen} titulo="Tu próximo libro te espera">
              <a href="/#catalog" className="text-primary underline-offset-4 hover:underline">Mira qué hay disponible en el catálogo</a>
            </Vacio>
          )}
          {activos.map((p) => {
            const faltan = diasHasta(p.fecha_limite)
            return (
              <article key={p.id} className={cn('flex gap-6 rounded-3xl border bg-card p-6 md:gap-8 md:p-8', p.vencido ? 'border-destructive/50' : 'border-border')}>
                <Portada libro={{ ...p.libro, estado: 'DISPONIBLE' }} className="w-24 shrink-0 md:w-32" />
                <div className="min-w-0 flex-1">
                <p className="text-muted-foreground">{p.libro.autor}</p>
                <h2 className="mt-1 text-2xl font-semibold md:text-3xl">{p.libro.titulo}</h2>
                <div className="mt-8 flex flex-wrap items-end justify-between gap-4">
                  <div>
                    <p className="text-muted-foreground">Devuélvelo hasta el</p>
                    <p className="font-heading text-2xl font-semibold">{fecha(p.fecha_limite)}</p>
                  </div>
                  <p className={cn('font-heading text-lg font-semibold', p.vencido ? 'text-destructive' : faltan <= 2 ? 'text-warm' : 'text-primary')}>
                    {p.vencido ? `Vencido hace ${plural(p.dias_retraso, 'día', 'días')}` : faltan === 0 ? 'Vence hoy' : `Faltan ${plural(faltan, 'día', 'días')}`}
                  </p>
                </div>
                </div>
              </article>
            )
          })}
        </section>

        {historial.length > 0 && (
          <section className="space-y-4">
            <h2 className="text-2xl font-semibold">Ya leíste</h2>
            <ul className="divide-y divide-border border-y border-border">
              {historial.map((p) => (
                <li key={p.id} className="flex flex-wrap items-center justify-between gap-3 py-5">
                  <div className="min-w-0">
                    <p className="font-medium">{p.libro.titulo}</p>
                    <p className="text-sm text-muted-foreground">{fecha(p.fecha_prestamo)} — {fecha(p.fecha_devolucion)}</p>
                  </div>
                  <EstadoPrestamo p={p} />
                </li>
              ))}
            </ul>
          </section>
        )}
      </main>
    </div>
  )
}
