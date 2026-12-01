import { useState } from 'react'
import { History, Phone, Plus, Users } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { PageHeader } from '@/components/app/page-header'
import { Iniciales, TipoLectorBadge, Vacio } from '@/components/app/estado'
import type { Lector } from '@/lib/api'
import { useCrearLector, useLectores, usePrestamosDe } from '@/lib/consultas'
import { fecha, plural } from '@/lib/format'

export default function Lectores() {
  const { data, isLoading } = useLectores()
  const [elegido, setElegido] = useState<Lector | null>(null)

  return (
    <>
      <PageHeader title="Lectores" description="Vecinos registrados. Toca uno para ver su historial." actions={<NuevoLector />} />
      <Card className="py-0">
        <CardContent className="px-0">
          {isLoading ? <div className="space-y-2 p-6">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-10 w-full" />)}</div>
            : data?.length === 0 ? <Vacio icon={Users} titulo="Aún no hay lectores" />
            : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="pl-6">Nombre</TableHead>
                    <TableHead>DNI</TableHead>
                    <TableHead>Teléfono</TableHead>
                    <TableHead>Apoderado</TableHead>
                    <TableHead className="pr-6">Tipo</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data?.map((l) => (
                    <TableRow key={l.dni} className="cursor-pointer" onClick={() => setElegido(l)}>
                      <TableCell className="py-3 pl-6">
                        <div className="flex items-center gap-2.5"><Iniciales nombre={l.nombre} /><span className="font-medium">{l.nombre}</span></div>
                      </TableCell>
                      <TableCell className="font-mono text-xs">{l.dni}</TableCell>
                      <TableCell className="tabular-nums text-muted-foreground">{l.telefono || '—'}</TableCell>
                      <TableCell className="text-muted-foreground">{l.apoderado || '—'}</TableCell>
                      <TableCell className="pr-6"><TipoLectorBadge tipo={l.tipo} /></TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
        </CardContent>
      </Card>
      <Historial lector={elegido} onClose={() => setElegido(null)} />
    </>
  )
}

function Historial({ lector, onClose }: { lector: Lector | null; onClose: () => void }) {
  const { data } = usePrestamosDe(lector?.dni ?? null)
  return (
    <Sheet open={!!lector} onOpenChange={(o) => !o && onClose()}>
      <SheetContent className="w-full sm:max-w-md">
        {lector && (
          <>
            <SheetHeader>
              <div className="flex items-center gap-3">
                <Iniciales nombre={lector.nombre} className="size-11 text-sm" />
                <div>
                  <SheetTitle>{lector.nombre}</SheetTitle>
                  <SheetDescription>DNI {lector.dni}{lector.apoderado && ` · apoderado ${lector.apoderado}`}</SheetDescription>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2 pt-2">
                <TipoLectorBadge tipo={lector.tipo} />
                {lector.telefono && <Badge variant="outline"><Phone /> {lector.telefono}</Badge>}
              </div>
            </SheetHeader>
            <div className="space-y-2 overflow-y-auto px-4 pb-6">
              <p className="text-sm font-medium">Historial · {plural(data?.length ?? 0, 'préstamo', 'préstamos')}</p>
              {data?.length === 0 && <Vacio icon={History} titulo="Sin préstamos todavía" className="py-6" />}
              {data?.map((p) => (
                <div key={p.id} className="rounded-xl border p-3">
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-medium">{p.libro.titulo}</p>
                    {p.activo
                      ? p.vencido ? <Badge variant="destructive">Vencido</Badge> : <Badge className="bg-amber-500/12 text-amber-300">En curso</Badge>
                      : p.dias_retraso > 0 ? <Badge variant="outline" className="text-destructive">{p.dias_retraso} d tarde</Badge>
                      : <Badge className="bg-emerald-500/12 text-emerald-300">A tiempo</Badge>}
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {fecha(p.fecha_prestamo)} → límite {fecha(p.fecha_limite)}
                    {p.fecha_devolucion && ` · devuelto ${fecha(p.fecha_devolucion)}`}
                  </p>
                </div>
              ))}
            </div>
          </>
        )}
      </SheetContent>
    </Sheet>
  )
}

const VACIO = { dni: '', nombre: '', telefono: '', menor: false, apoderado: '' }

function NuevoLector() {
  const [abierto, setAbierto] = useState(false)
  const [form, setForm] = useState(VACIO)
  const crear = useCrearLector()
  const valido = /^\d{8}$/.test(form.dni) && form.nombre.trim() && (!form.menor || form.apoderado.trim())

  return (
    <Dialog open={abierto} onOpenChange={setAbierto}>
      <DialogTrigger asChild><Button><Plus /> Nuevo lector</Button></DialogTrigger>
      <DialogContent>
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault()
            crear.mutate(form, { onSuccess: () => { setForm(VACIO); setAbierto(false) } })
          }}
        >
          <DialogHeader>
            <DialogTitle>Nuevo lector</DialogTitle>
            <DialogDescription>Los menores de edad se registran con un apoderado.</DialogDescription>
          </DialogHeader>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-2">
              <Label htmlFor="dni">DNI</Label>
              <Input id="dni" inputMode="numeric" maxLength={8} value={form.dni} onChange={(e) => setForm({ ...form, dni: e.target.value.replace(/\D/g, '') })} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="tel">Celular</Label>
              <Input id="tel" inputMode="tel" placeholder="987654321" value={form.telefono} onChange={(e) => setForm({ ...form, telefono: e.target.value })} />
            </div>
          </div>
          <div className="space-y-2">
            <Label htmlFor="nombre">Nombre completo</Label>
            <Input id="nombre" value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-2 rounded-xl bg-muted p-1">
            {[false, true].map((menor) => (
              <button key={String(menor)} type="button" onClick={() => setForm({ ...form, menor })}
                className={`rounded-lg py-2 text-sm font-medium transition ${form.menor === menor ? 'bg-card shadow-sm' : 'text-muted-foreground'}`}>
                {menor ? 'Menor de edad · 7 días' : 'Adulto · 14 días'}
              </button>
            ))}
          </div>
          {form.menor && (
            <div className="space-y-2">
              <Label htmlFor="apoderado">Apoderado</Label>
              <Input id="apoderado" value={form.apoderado} onChange={(e) => setForm({ ...form, apoderado: e.target.value })} />
            </div>
          )}
          <DialogFooter>
            <Button type="submit" disabled={!valido || crear.isPending}>Guardar</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
