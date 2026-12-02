import { useDeferredValue, useEffect, useMemo, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { ArrowRight, BookOpen, Clock, MapPin, Search } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { EstadoLibroBadge, Vacio } from '@/components/app/estado'
import { Barra } from '@/components/sitio/barra'
import { Estante } from '@/components/sitio/estante'
import { Marca } from '@/components/sitio/marca'
import { Portada } from '@/components/sitio/portada'
import { useDestacados, useLibros } from '@/lib/consultas'
import { inicioDe, useSesion } from '@/lib/sesion'
import { cn } from '@/lib/utils'

const PASOS = [
  ['Trae tu DNI', 'Te registramos en el mostrador la primera vez. Si eres menor, viene contigo tu apoderado.'],
  ['Elige tu libro', 'Si en el catálogo aparece disponible, está en el estante esperándote.'],
  ['Devuélvelo a tiempo', 'Tienes 14 días, o 7 si eres menor. Te recordamos la fecha por WhatsApp.'],
]

const sinTildes = (t: string) => t.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()

export default function Inicio() {
  const { cuenta } = useSesion()
  const { data: libros, isLoading } = useLibros()
  const { data: destacados } = useDestacados()
  const [texto, setTexto] = useState('')
  const [genero, setGenero] = useState('Todos')
  const [soloLibres, setSoloLibres] = useState(false)
  const q = sinTildes(useDeferredValue(texto))

  const generos = useMemo(() => ['Todos', ...new Set((libros ?? []).map((b) => b.genero).filter(Boolean))], [libros])
  const pedidos = useMemo(() => new Set(destacados?.slice(0, 3).map((d) => d.titulo)), [destacados])
  const disponibles = libros?.filter((b) => b.estado === 'DISPONIBLE').length ?? 0
  const visibles = (libros ?? []).filter((b) =>
    (genero === 'Todos' || b.genero === genero)
    && (!soloLibres || b.estado === 'DISPONIBLE')
    && (!q || sinTildes(`${b.titulo} ${b.autor} ${b.genero}`).includes(q)))

  const { hash } = useLocation()
  useEffect(() => {
    if (hash && libros) document.getElementById(hash.slice(1))?.scrollIntoView({ behavior: 'smooth' })
  }, [hash, libros])

  const elegir = (codigo: string) => {
    setTexto(''); setGenero('Todos'); setSoloLibres(false)
    requestAnimationFrame(() => {
      const el = document.getElementById(`libro-${codigo}`)
      el?.scrollIntoView({ behavior: 'smooth', block: 'center' })
      el?.focus({ preventScroll: true })
    })
  }

  return (
    <div className="min-h-full bg-background">
      <Barra>
        <Link to="/" aria-label="BiblioVES, inicio"><Marca /></Link>
        <nav className="flex items-center gap-1 md:gap-2">
          <a href="#catalog" className="hidden rounded-lg px-3 py-2 text-muted-foreground hover:text-foreground md:inline">Catálogo</a>
          <a href="#visit" className="hidden rounded-lg px-3 py-2 text-muted-foreground hover:text-foreground md:inline">Horario</a>
          <Button asChild variant={cuenta ? 'outline' : 'default'}>
            <Link to={cuenta ? inicioDe(cuenta.rol) : '/login'}>{cuenta ? 'Ir a mi panel' : 'Ingresar'}</Link>
          </Button>
        </nav>
      </Barra>

      <section className="mx-auto max-w-6xl px-5 pt-10 md:px-8 md:pt-20">
        <h1 className="max-w-4xl text-[2.6rem] leading-[1.05] font-semibold md:text-7xl">
          Mira qué hay en el estante <span className="text-primary">antes de venir.</span>
        </h1>
        <p className="mt-6 max-w-2xl text-lg text-muted-foreground md:text-xl">
          El catálogo en vivo de la Biblioteca Municipal Mario Vargas Llosa, en Villa El Salvador. El préstamo es gratis con tu DNI.
        </p>
        <div className="relative mt-10 max-w-xl">
          <Search className="pointer-events-none absolute top-1/2 left-5 size-5 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && document.getElementById('catalog')?.scrollIntoView({ behavior: 'smooth' })}
            placeholder="Busca un título, autor o género"
            aria-label="Buscar en el catálogo"
            className="h-14 rounded-2xl pl-13 text-lg"
          />
        </div>

        <div className="mt-16 md:mt-24">
          {isLoading ? <Skeleton className="h-56 w-full" /> : <Estante libros={libros ?? []} onElegir={elegir} />}
          <p className="mt-4 flex flex-wrap gap-x-6 gap-y-1 text-muted-foreground">
            <span><b className="font-semibold text-foreground tabular-nums">{disponibles}</b> en el estante</span>
            <span><b className="font-semibold text-foreground tabular-nums">{(libros?.length ?? 0) - disponibles}</b> prestados ahora</span>
          </p>
        </div>
      </section>

      <section id="catalog" className="mx-auto max-w-6xl scroll-mt-20 px-5 pt-24 md:px-8 md:pt-36">
        <div className="flex flex-wrap items-end justify-between gap-6">
          <h2 className="text-3xl font-semibold md:text-5xl">Catálogo</h2>
          <label className="flex cursor-pointer items-center gap-3 text-muted-foreground select-none">
            <input type="checkbox" checked={soloLibres} onChange={(e) => setSoloLibres(e.target.checked)} className="size-5 accent-[var(--primary)]" />
            Solo disponibles
          </label>
        </div>
        <div className="mt-6 flex gap-1 overflow-x-auto border-b border-border [scrollbar-width:none]" role="tablist" aria-label="Género">
          {generos.map((g) => (
            <button
              key={g}
              role="tab"
              aria-selected={genero === g}
              onClick={() => setGenero(g)}
              className={cn('-mb-px shrink-0 border-b-2 px-3 py-3 whitespace-nowrap transition-colors focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none',
                genero === g ? 'border-primary font-medium text-foreground' : 'border-transparent text-muted-foreground hover:text-foreground')}
            >
              {g}
            </button>
          ))}
        </div>

        {isLoading ? (
          <div className="mt-10 grid grid-cols-2 gap-x-5 gap-y-10 md:grid-cols-3 lg:grid-cols-4">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="aspect-[2/3]" />)}</div>
        ) : visibles.length === 0 ? (
          <Vacio icon={BookOpen} titulo="No encontramos ese libro">Prueba con otra palabra o quita los filtros.</Vacio>
        ) : (
          <ul className="mt-10 grid grid-cols-2 gap-x-5 gap-y-10 md:grid-cols-3 lg:grid-cols-4">
            {visibles.map((b) => (
              <li key={b.codigo} id={`libro-${b.codigo}`} tabIndex={-1}
                className="group rounded-2xl outline-none focus-visible:ring-2 focus-visible:ring-ring focus:[&>div:first-child]:ring-2 focus:[&>div:first-child]:ring-primary">
                <Portada libro={b} className="transition-transform duration-300 group-hover:-translate-y-1" />
                <div className="mt-4 space-y-1">
                  <p className="text-sm text-muted-foreground">{b.genero}{pedidos.has(b.titulo) && ' · de los más pedidos'}</p>
                  <h3 className="text-lg leading-snug font-semibold">{b.titulo}</h3>
                  <p className="text-muted-foreground">{b.autor}</p>
                  <div className="pt-2"><EstadoLibroBadge estado={b.estado} /></div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="mx-auto max-w-6xl px-5 pt-24 md:px-8 md:pt-36">
        <h2 className="text-3xl font-semibold md:text-5xl">Cómo llevarte un libro</h2>
        <ol className="mt-10 grid gap-10 md:grid-cols-3 md:gap-8">
          {PASOS.map(([titulo, texto], i) => (
            <li key={titulo} className="border-t border-border pt-6">
              <span className="font-heading text-5xl font-semibold text-primary tabular-nums">{i + 1}</span>
              <h3 className="mt-4 text-xl font-semibold">{titulo}</h3>
              <p className="mt-2 text-muted-foreground">{texto}</p>
            </li>
          ))}
        </ol>
      </section>

      <section id="visit" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-24 md:px-8 md:py-36">
        <div className="grid gap-10 rounded-3xl bg-card p-8 md:grid-cols-[1.4fr_1fr] md:p-14">
          <div>
            <h2 className="text-3xl font-semibold md:text-4xl">Visítanos</h2>
            <p className="mt-6 flex gap-3 text-lg"><MapPin className="mt-1 size-5 shrink-0 text-primary" />3.er piso del Gran Palacio de la Juventud, Plaza de la Familia (av. Central con av. Bolívar), Villa El Salvador.</p>
            <p className="mt-4 flex gap-3 text-lg"><Clock className="mt-1 size-5 shrink-0 text-primary" />Lunes a viernes, de 8:30 a. m. a 1:00 p. m. y de 2:00 p. m. a 5:00 p. m.</p>
          </div>
          <div className="flex flex-col justify-end gap-4 md:border-l md:border-border md:pl-10">
            <p className="text-muted-foreground">¿Ya tienes cuenta? Revisa qué libros tienes y hasta cuándo.</p>
            <Button asChild size="lg" className="self-start">
              <Link to={cuenta ? inicioDe(cuenta.rol) : '/login'}>{cuenta ? 'Ir a mi panel' : 'Ingresar'} <ArrowRight /></Link>
            </Button>
          </div>
        </div>
      </section>

      <footer className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 border-t border-border px-5 py-8 text-sm text-muted-foreground md:px-8">
        <span>Municipalidad de Villa El Salvador · Biblioteca Municipal Mario Vargas Llosa</span>
        <span>BiblioVES 2026</span>
      </footer>
    </div>
  )
}
