import { useDeferredValue, useState } from 'react'
import { Link } from 'react-router-dom'
import { BookOpen, Plus, Search } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { PageHeader } from '@/components/app/page-header'
import { EstadoLibroBadge, Vacio } from '@/components/app/estado'
import { Portada } from '@/components/sitio/portada'
import { useCambiarPortada, useCrearLibro, useLibros } from '@/lib/consultas'
import type { Libro } from '@/lib/api'

export default function Catalogo() {
  const [texto, setTexto] = useState('')
  const q = useDeferredValue(texto)
  const { data, isLoading } = useLibros(q)
  const disponibles = data?.filter((b) => b.estado === 'DISPONIBLE').length ?? 0

  return (
    <>
      <PageHeader
        title="Catálogo"
        description={data ? `${data.length} libros · ${disponibles} disponibles` : 'Libros de la biblioteca'}
        actions={<NuevoLibro />}
      />
      <div className="relative max-w-md">
        <Search className="pointer-events-none absolute top-1/2 left-4 size-[1.1rem] -translate-y-1/2 text-muted-foreground" />
        <Input placeholder="Buscar por título, autor, código o género" value={texto} onChange={(e) => setTexto(e.target.value)} className="pl-11" />
      </div>
      <Card className="py-0">
        <CardContent className="px-0">
          {isLoading ? <div className="space-y-2 p-6">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-9 w-full" />)}</div>
            : data?.length === 0 ? <Vacio icon={BookOpen} titulo="Sin resultados">Prueba con otra palabra.</Vacio>
            : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="pl-6">Código</TableHead>
                    <TableHead>Título</TableHead>
                    <TableHead>Autor</TableHead>
                    <TableHead>Género</TableHead>
                    <TableHead>Estado</TableHead>
                    <TableHead className="pr-6" />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data?.map((b) => (
                    <TableRow key={b.codigo}>
                      <TableCell className="pl-6 font-mono text-sm text-muted-foreground">{b.codigo}</TableCell>
                      <TableCell>
                        <div className="flex items-center gap-4">
                          <CambiarPortada libro={b} />
                          <span className="font-medium">{b.titulo}</span>
                        </div>
                      </TableCell>
                      <TableCell className="text-muted-foreground">{b.autor}</TableCell>
                      <TableCell className="text-muted-foreground">{b.genero}</TableCell>
                      <TableCell><EstadoLibroBadge estado={b.estado} /></TableCell>
                      <TableCell className="pr-6 text-right">
                        {b.estado === 'DISPONIBLE' && (
                          <Button asChild size="sm" variant="ghost"><Link to={`/app/loans?book=${b.codigo}`}>Prestar</Link></Button>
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

const VACIO = { codigo: '', titulo: '', autor: '', genero: '' }

function NuevoLibro() {
  const [abierto, setAbierto] = useState(false)
  const [form, setForm] = useState(VACIO)
  const crear = useCrearLibro()
  const campo = (k: keyof typeof VACIO) => ({
    id: k, value: form[k], onChange: (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value }),
  })

  return (
    <Dialog open={abierto} onOpenChange={setAbierto}>
      <DialogTrigger asChild><Button><Plus /> Nuevo libro</Button></DialogTrigger>
      <DialogContent>
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault()
            crear.mutate(form, { onSuccess: () => { setForm(VACIO); setAbierto(false) } })
          }}
        >
          <DialogHeader>
            <DialogTitle>Nuevo libro</DialogTitle>
            <DialogDescription>Entra al catálogo como disponible.</DialogDescription>
          </DialogHeader>
          <div className="grid grid-cols-3 gap-3">
            <div className="space-y-2"><Label htmlFor="codigo">Código</Label><Input placeholder="L016" maxLength={10} {...campo('codigo')} /></div>
            <div className="col-span-2 space-y-2"><Label htmlFor="titulo">Título</Label><Input {...campo('titulo')} /></div>
          </div>
          <div className="space-y-2"><Label htmlFor="autor">Autor</Label><Input {...campo('autor')} /></div>
          <div className="space-y-2"><Label htmlFor="genero">Género</Label><Input placeholder="Novela, Cuentos, Poesía…" {...campo('genero')} /></div>
          <DialogFooter>
            <Button type="submit" disabled={!form.codigo.trim() || !form.titulo.trim() || crear.isPending}>Guardar</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

function CambiarPortada({ libro }: { libro: Libro }) {
  const [abierto, setAbierto] = useState(false)
  const [url, setUrl] = useState(libro.portada)
  const cambiar = useCambiarPortada()
  const guardar = (portada: string) => cambiar.mutate({ codigo: libro.codigo, portada }, { onSuccess: () => setAbierto(false) })

  return (
    <Dialog open={abierto} onOpenChange={(o) => { setAbierto(o); setUrl(libro.portada) }}>
      <DialogTrigger asChild>
        <button className="w-10 shrink-0 rounded-md focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none" aria-label={`Cambiar portada de ${libro.titulo}`} title="Cambiar portada">
          <Portada libro={{ ...libro, estado: 'DISPONIBLE' }} chica className="rounded-md" />
        </button>
      </DialogTrigger>
      <DialogContent>
        <form className="space-y-5" onSubmit={(e) => { e.preventDefault(); guardar(url) }}>
          <DialogHeader>
            <DialogTitle>Portada de “{libro.titulo}”</DialogTitle>
            <DialogDescription>Pega el enlace de la imagen de tu edición, o búscala otra vez en Open Library.</DialogDescription>
          </DialogHeader>
          <div className="flex gap-5">
            <Portada libro={{ ...libro, portada: url, estado: 'DISPONIBLE' }} className="w-28 shrink-0" />
            <div className="min-w-0 flex-1 space-y-2">
              <Label htmlFor="portada">Enlace de la imagen</Label>
              <Input id="portada" placeholder="https://…" value={url} onChange={(e) => setUrl(e.target.value.trim())} />
            </div>
          </div>
          <DialogFooter className="gap-2">
            <Button type="button" variant="outline" disabled={cambiar.isPending} onClick={() => guardar('')}>Buscar de nuevo</Button>
            <Button type="submit" disabled={cambiar.isPending || url === libro.portada}>Guardar</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
