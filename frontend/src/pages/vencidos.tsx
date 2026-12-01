import { CheckCircle2, MessageCircle, PhoneOff } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { PageHeader } from '@/components/app/page-header'
import { Iniciales, Vacio } from '@/components/app/estado'
import { usePrestamos } from '@/lib/consultas'
import { fecha, plural } from '@/lib/format'

export default function Vencidos() {
  const { data, isLoading } = usePrestamos('vencidos')
  const ordenados = [...(data ?? [])].sort((a, b) => b.dias_retraso - a.dias_retraso)

  return (
    <>
      <PageHeader
        title="Vencidos"
        description="Préstamos que pasaron su fecha límite. El recordatorio se abre en WhatsApp con el mensaje listo; a los menores se les escribe por su apoderado."
      />
      <Card className="py-0">
        <CardContent className="px-0">
          {isLoading ? <div className="space-y-2 p-6">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-10 w-full" />)}</div>
            : ordenados.length === 0 ? <Vacio icon={CheckCircle2} titulo="No hay préstamos vencidos">Todos los libros están dentro de su plazo.</Vacio>
            : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="pl-6">Lector</TableHead>
                    <TableHead>Libro</TableHead>
                    <TableHead>Venció</TableHead>
                    <TableHead>Retraso</TableHead>
                    <TableHead className="pr-6 text-right">Recordatorio</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {ordenados.map((p) => (
                    <TableRow key={p.id}>
                      <TableCell className="py-3 pl-6">
                        <div className="flex items-center gap-2.5">
                          <Iniciales nombre={p.lector.nombre} />
                          <div>
                            <p className="font-medium">{p.lector.nombre}</p>
                            <p className="text-xs text-muted-foreground">
                              {p.lector.apoderado ? `Apoderado: ${p.lector.apoderado}` : `DNI ${p.lector.dni}`}
                            </p>
                          </div>
                        </div>
                      </TableCell>
                      <TableCell className="max-w-60 truncate">{p.libro.titulo}</TableCell>
                      <TableCell className="tabular-nums">{fecha(p.fecha_limite)}</TableCell>
                      <TableCell className="font-medium text-destructive tabular-nums">{plural(p.dias_retraso, 'día', 'días')}</TableCell>
                      <TableCell className="pr-6 text-right">
                        {p.whatsapp ? (
                          <Button asChild size="sm" className="bg-none bg-[#25d366] text-[#062d16] hover:bg-[#2ee676]">
                            <a href={p.whatsapp} target="_blank" rel="noreferrer"><MessageCircle /> WhatsApp</a>
                          </Button>
                        ) : (
                          <span className="inline-flex items-center gap-1.5 text-xs text-muted-foreground"><PhoneOff className="size-3.5" /> Sin teléfono</span>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
        </CardContent>
      </Card>
    </>
  )
}
