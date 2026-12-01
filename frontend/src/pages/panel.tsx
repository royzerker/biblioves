import { Link } from 'react-router-dom'
import { AlarmClock, BookOpenCheck, CheckCircle2, Hourglass, Library, MessageCircle } from 'lucide-react'
import { Bar, BarChart, Cell, Pie, PieChart, XAxis, YAxis } from 'recharts'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from '@/components/ui/chart'
import { Skeleton } from '@/components/ui/skeleton'
import { Button } from '@/components/ui/button'
import { KpiCard } from '@/components/app/kpi-card'
import { PageHeader } from '@/components/app/page-header'
import { Iniciales, Vacio } from '@/components/app/estado'
import { useIndicadores, usePrestamos } from '@/lib/consultas'
import { plural } from '@/lib/format'

const cantidad: ChartConfig = { cantidad: { label: 'Préstamos', color: 'var(--chart-1)' } }
const COLORES = ['var(--chart-1)', 'var(--chart-2)', 'var(--chart-3)', 'var(--chart-4)', 'var(--chart-5)']

export default function Panel() {
  const { data, isLoading } = useIndicadores()
  const vencidos = usePrestamos('vencidos')
  const tipos = (data?.por_tipo_lector ?? []).map((t) => ({ ...t, nombre: t.nombre === 'MENOR' ? 'Menores' : 'Adultos' }))

  return (
    <>
      <PageHeader title="Panel" description="Cómo va el préstamo de libros en la biblioteca." />

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <KpiCard label="Préstamos" value={data?.total} icon={Library} loading={isLoading} hint="Historial completo" />
        <KpiCard label="En curso" value={data?.activos} icon={BookOpenCheck} loading={isLoading} hint="Libros fuera de la biblioteca" />
        <KpiCard label="Vencidos" value={data?.vencidos} icon={AlarmClock} loading={isLoading} tono="alerta" hint="Pasaron su fecha límite" />
        <KpiCard label="Devueltos a tiempo" value={data?.a_tiempo} suffix="%" icon={CheckCircle2} loading={isLoading} tono="bien" hint="Sobre los ya devueltos" />
        <KpiCard label="Retraso promedio" value={data?.retraso_promedio} suffix=" días" icon={Hourglass} loading={isLoading} hint="Entre los que se pasaron" />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Libros más prestados</CardTitle>
            <CardDescription>Los cinco títulos que más salen.</CardDescription>
          </CardHeader>
          <CardContent>
            {isLoading ? <Skeleton className="h-64 w-full" /> : (
              <ChartContainer config={cantidad} className="h-64 w-full">
                <BarChart data={data?.mas_prestados} layout="vertical" margin={{ left: 8, right: 16 }}>
                  <XAxis type="number" allowDecimals={false} hide />
                  <YAxis type="category" dataKey="nombre" width={190} tickLine={false} axisLine={false} />
                  <ChartTooltip cursor={false} content={<ChartTooltipContent hideIndicator />} />
                  <Bar dataKey="cantidad" fill="var(--color-cantidad)" radius={6} barSize={22} />
                </BarChart>
              </ChartContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Adultos y menores</CardTitle>
            <CardDescription>Quién se lleva los libros.</CardDescription>
          </CardHeader>
          <CardContent>
            {isLoading ? <Skeleton className="mx-auto size-48 rounded-full" /> : (
              <>
                <ChartContainer config={cantidad} className="mx-auto aspect-square h-48">
                  <PieChart>
                    <ChartTooltip content={<ChartTooltipContent nameKey="nombre" hideIndicator />} />
                    <Pie data={tipos} dataKey="cantidad" nameKey="nombre" innerRadius={52} strokeWidth={4} stroke="var(--card)">
                      {tipos.map((t, i) => <Cell key={t.nombre} fill={COLORES[i + 1]} />)}
                    </Pie>
                  </PieChart>
                </ChartContainer>
                <div className="mt-3 flex justify-center gap-4 text-sm">
                  {tipos.map((t, i) => (
                    <span key={t.nombre} className="inline-flex items-center gap-1.5">
                      <span className="size-2.5 rounded-full" style={{ background: COLORES[i + 1] }} />
                      {t.nombre} <span className="tabular-nums text-muted-foreground">{t.cantidad}</span>
                    </span>
                  ))}
                </div>
              </>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Préstamos por género</CardTitle>
            <CardDescription>Qué se lee en Villa El Salvador.</CardDescription>
          </CardHeader>
          <CardContent>
            {isLoading ? <Skeleton className="h-56 w-full" /> : (
              <ChartContainer config={cantidad} className="h-56 w-full">
                <BarChart data={data?.por_genero} margin={{ top: 8 }}>
                  <XAxis dataKey="nombre" tickLine={false} axisLine={false} interval={0} fontSize={11} />
                  <YAxis allowDecimals={false} width={28} tickLine={false} axisLine={false} />
                  <ChartTooltip cursor={false} content={<ChartTooltipContent hideIndicator />} />
                  <Bar dataKey="cantidad" fill="var(--chart-2)" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ChartContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Por avisar</CardTitle>
            <CardDescription>Préstamos vencidos sin devolver.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {vencidos.data?.length === 0 && <Vacio icon={CheckCircle2} titulo="Todo al día" className="py-6" />}
            {vencidos.data?.slice(0, 4).map((p) => (
              <div key={p.id} className="flex items-center gap-3">
                <Iniciales nombre={p.lector.nombre} />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium">{p.lector.nombre}</p>
                  <p className="truncate text-xs text-muted-foreground">{p.libro.titulo}</p>
                </div>
                <span className="text-xs font-medium text-destructive tabular-nums">{plural(p.dias_retraso, 'día', 'días')}</span>
              </div>
            ))}
            {!!vencidos.data?.length && (
              <Button asChild variant="outline" size="sm" className="w-full">
                <Link to="/vencidos"><MessageCircle /> Enviar recordatorios</Link>
              </Button>
            )}
          </CardContent>
        </Card>
      </div>
    </>
  )
}
