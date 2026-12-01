import { useState } from 'react'
import { History, Undo2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { PageHeader } from '@/components/app/page-header'
import { Vacio } from '@/components/app/estado'
import { useDevolver, usePrestamos } from '@/lib/consultas'
import { fecha, plural } from '@/lib/format'

export default function Devoluciones() {
  const [codigo, setCodigo] = useState('')
  const activos = usePrestamos('activos')
  const todos = usePrestamos('todos')
  const devolver = useDevolver()
  const recientes = (todos.data ?? [])
    .filter((p) => p.fecha_devolucion)
    .sort((a, b) => b.fecha_devolucion!.localeCompare(a.fecha_devolucion!))
    .slice(0, 8)

  return (
    <>
      <PageHeader title="Devoluciones" description="Recibe un libro por su código: vuelve a quedar disponible en el catálogo." />

      <Card>
        <CardContent>
          <form
            className="flex flex-col gap-3 sm:flex-row"
            onSubmit={(e) => { e.preventDefault(); devolver.mutate(codigo, { onSuccess: () => setCodigo('') }) }}
          >
            <Input placeholder="Código del libro, p. ej. L006" value={codigo} onChange={(e) => setCodigo(e.target.value.toUpperCase())}
              className="h-11 font-mono sm:max-w-xs" autoFocus />
            <Button type="submit" size="lg" disabled={!codigo.trim() || devolver.isPending}><Undo2 /> Registrar devolución</Button>
          </form>
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Por recibir</CardTitle>
            <CardDescription>Libros prestados ahora mismo.</CardDescription>
          </CardHeader>
          <CardContent className="px-0">
            {activos.data?.length === 0 ? <Vacio icon={Undo2} titulo="No hay libros por recibir" /> : (
              <Table>
                <TableBody>
                  {activos.data?.map((p) => (
                    <TableRow key={p.id}>
                      <TableCell className="pl-6 font-mono text-xs text-muted-foreground">{p.libro.codigo}</TableCell>
                      <TableCell>
                        <p className="max-w-56 truncate font-medium">{p.libro.titulo}</p>
                        <p className="text-xs text-muted-foreground">{p.lector.nombre} · vence {fecha(p.fecha_limite)}</p>
                      </TableCell>
                      <TableCell className="pr-6 text-right">
                        <Button size="sm" variant={p.vencido ? 'destructive' : 'outline'} disabled={devolver.isPending}
                          onClick={() => devolver.mutate(p.libro.codigo)}>
                          Recibir
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Últimas devoluciones</CardTitle>
            <CardDescription>Con su puntualidad.</CardDescription>
          </CardHeader>
          <CardContent className="px-0">
            {recientes.length === 0 ? <Vacio icon={History} titulo="Aún no hay devoluciones" /> : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="pl-6">Libro</TableHead>
                    <TableHead>Devuelto</TableHead>
                    <TableHead className="pr-6 text-right">Estado</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {recientes.map((p) => (
                    <TableRow key={p.id}>
                      <TableCell className="pl-6">
                        <p className="max-w-52 truncate font-medium">{p.libro.titulo}</p>
                        <p className="text-xs text-muted-foreground">{p.lector.nombre}</p>
                      </TableCell>
                      <TableCell className="tabular-nums">{fecha(p.fecha_devolucion)}</TableCell>
                      <TableCell className="pr-6 text-right">
                        {p.dias_retraso > 0
                          ? <Badge variant="destructive">{plural(p.dias_retraso, 'día', 'días')} tarde</Badge>
                          : <Badge className="bg-emerald-500/12 text-emerald-300">A tiempo</Badge>}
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
