import { useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { AlertTriangle, BookOpenCheck, CalendarClock, UserRound } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { PageHeader } from '@/components/app/page-header'
import { Iniciales, TipoLectorBadge, Vacio } from '@/components/app/estado'
import { useLectores, useLibros, usePrestamos, usePrestar } from '@/lib/consultas'
import { fecha, hoyMas } from '@/lib/format'
import { cn } from '@/lib/utils'

export default function Prestamos() {
  const [params] = useSearchParams()
  const [dni, setDni] = useState('')
  const [codigo, setCodigo] = useState(params.get('libro') ?? '')
  const lectores = useLectores()
  const libros = useLibros()
  const activos = usePrestamos('activos')
  const prestar = usePrestar()

  const lector = lectores.data?.find((l) => l.dni === dni)
  const disponibles = useMemo(() => libros.data?.filter((b) => b.estado === 'DISPONIBLE') ?? [], [libros.data])
  const vencido = activos.data?.find((p) => p.lector.dni === dni && p.vencido)

  const registrar = (e: React.FormEvent) => {
    e.preventDefault()
    prestar.mutate({ dni, codigo }, { onSuccess: () => { setCodigo(''); setDni('') } })
  }

  return (
    <>
      <PageHeader title="Préstamos" description="Registra la salida de un libro: el sistema calcula la fecha límite según el tipo de lector." />

      <div className="grid gap-4 lg:grid-cols-5">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Nuevo préstamo</CardTitle>
            <CardDescription>Adultos 14 días · menores 7 días.</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={registrar} className="space-y-5">
              <div className="space-y-2">
                <Label htmlFor="dni">DNI del lector</Label>
                <Input id="dni" inputMode="numeric" maxLength={8} placeholder="70123456" value={dni}
                  onChange={(e) => setDni(e.target.value.replace(/\D/g, ''))} list="lista-lectores" autoComplete="off" />
                <datalist id="lista-lectores">
                  {lectores.data?.map((l) => <option key={l.dni} value={l.dni}>{l.nombre}</option>)}
                </datalist>
                <LectorElegido dni={dni} nombre={lector?.nombre} tipo={lector?.tipo} apoderado={lector?.apoderado} />
              </div>

              <div className="space-y-2">
                <Label>Libro</Label>
                <Select value={codigo} onValueChange={setCodigo}>
                  <SelectTrigger className="w-full"><SelectValue placeholder="Elige un libro disponible" /></SelectTrigger>
                  <SelectContent>
                    {disponibles.map((b) => (
                      <SelectItem key={b.codigo} value={b.codigo}>
                        <span className="font-mono text-xs text-muted-foreground">{b.codigo}</span> {b.titulo}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {vencido && (
                <p className="flex gap-2 rounded-xl border border-destructive/30 bg-destructive/10 p-3 text-sm text-destructive">
                  <AlertTriangle className="mt-0.5 size-4 shrink-0" />
                  Tiene “{vencido.libro.titulo}” vencido desde el {fecha(vencido.fecha_limite)}: debe devolverlo antes de llevarse otro.
                </p>
              )}

              {lector && (
                <div className="flex items-center gap-3 rounded-xl bg-muted/60 p-3 text-sm">
                  <CalendarClock className="size-5 text-primary" />
                  <div>
                    <p className="text-muted-foreground">Fecha límite de devolución</p>
                    <p className="font-semibold">{fecha(hoyMas(lector.dias_prestamo))} <span className="font-normal text-muted-foreground">({lector.dias_prestamo} días)</span></p>
                  </div>
                </div>
              )}

              <Button type="submit" className="w-full" disabled={!lector || !codigo || !!vencido || prestar.isPending}>
                <BookOpenCheck /> Registrar préstamo
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="lg:col-span-3">
          <CardHeader>
            <CardTitle>En curso</CardTitle>
            <CardDescription>{activos.data?.length ?? 0} libros fuera de la biblioteca.</CardDescription>
          </CardHeader>
          <CardContent className="px-0">
            {activos.data?.length === 0 ? <Vacio icon={BookOpenCheck} titulo="No hay préstamos en curso" /> : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="pl-6">Lector</TableHead>
                    <TableHead>Libro</TableHead>
                    <TableHead className="pr-6 text-right">Vence</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {activos.data?.map((p) => (
                    <TableRow key={p.id}>
                      <TableCell className="pl-6">
                        <div className="flex items-center gap-2.5">
                          <Iniciales nombre={p.lector.nombre} />
                          <span className="font-medium">{p.lector.nombre}</span>
                        </div>
                      </TableCell>
                      <TableCell className="max-w-56 truncate">{p.libro.titulo}</TableCell>
                      <TableCell className={cn('pr-6 text-right tabular-nums', p.vencido && 'font-medium text-destructive')}>
                        {fecha(p.fecha_limite)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </>
  )
}

function LectorElegido({ dni, nombre, tipo, apoderado }: { dni: string; nombre?: string; tipo?: 'ADULTO' | 'MENOR'; apoderado?: string }) {
  if (dni.length < 8) return null
  if (!nombre || !tipo) {
    return <p className="flex items-center gap-1.5 text-sm text-destructive"><UserRound className="size-4" /> No hay un lector con ese DNI.</p>
  }
  return (
    <div className="flex items-center gap-2.5 pt-1">
      <Iniciales nombre={nombre} />
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium">{nombre}</p>
        {apoderado && <p className="truncate text-xs text-muted-foreground">Apoderado: {apoderado}</p>}
      </div>
      <TipoLectorBadge tipo={tipo} />
    </div>
  )
}
