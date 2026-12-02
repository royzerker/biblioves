import { useState } from 'react'
import { KeyRound, Plus } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { PageHeader } from '@/components/app/page-header'
import { Iniciales, Vacio } from '@/components/app/estado'
import type { Rol } from '@/lib/api'
import { useCrearCuenta, useCuentas, useLectores } from '@/lib/consultas'
import { NOMBRE_ROL } from '@/lib/sesion'

export default function Cuentas() {
  const { data, isLoading } = useCuentas()
  return (
    <>
      <PageHeader title="Cuentas" description="Quién puede ingresar a BiblioVES y qué puede hacer." actions={<NuevaCuenta />} />
      <Card className="py-0">
        <CardContent className="px-0">
          {isLoading ? <div className="space-y-3 p-6">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-10 w-full" />)}</div>
            : data?.length === 0 ? <Vacio icon={KeyRound} titulo="Aún no hay cuentas">Crea la primera con «Nueva cuenta».</Vacio>
            : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="pl-6">Nombre</TableHead>
                    <TableHead>Usuario</TableHead>
                    <TableHead className="pr-6">Rol</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data?.map((c) => (
                    <TableRow key={c.usuario}>
                      <TableCell className="pl-6">
                        <div className="flex items-center gap-3"><Iniciales nombre={c.nombre} /><span className="font-medium">{c.nombre}</span></div>
                      </TableCell>
                      <TableCell className="font-mono text-sm text-muted-foreground">{c.usuario}</TableCell>
                      <TableCell className="pr-6">{NOMBRE_ROL[c.rol]}</TableCell>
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

const VACIA = { rol: 'BIBLIOTECARIO' as Rol, usuario: '', nombre: '', clave: '', dni: '' }

function NuevaCuenta() {
  const [abierto, setAbierto] = useState(false)
  const [form, setForm] = useState(VACIA)
  const crear = useCrearCuenta()
  const lectores = useLectores()
  const esLector = form.rol === 'LECTOR'
  const valido = form.nombre.trim() && form.usuario.trim().length >= 3 && form.clave.length >= 6 && (!esLector || form.dni)

  const elegirLector = (dni: string) => {
    const l = lectores.data?.find((x) => x.dni === dni)
    setForm({ ...form, dni, usuario: dni, nombre: l?.nombre ?? form.nombre })
  }

  return (
    <Dialog open={abierto} onOpenChange={setAbierto}>
      <DialogTrigger asChild><Button><Plus /> Nueva cuenta</Button></DialogTrigger>
      <DialogContent>
        <form className="space-y-5" onSubmit={(e) => {
          e.preventDefault()
          crear.mutate(form, { onSuccess: () => { setForm(VACIA); setAbierto(false) } })
        }}>
          <DialogHeader>
            <DialogTitle>Nueva cuenta</DialogTitle>
            <DialogDescription>Un lector ingresa con su DNI y solo ve sus préstamos.</DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <Label>Rol</Label>
            <Select value={form.rol} onValueChange={(rol) => setForm({ ...VACIA, rol: rol as Rol })}>
              <SelectTrigger className="w-full"><SelectValue /></SelectTrigger>
              <SelectContent>
                {(['BIBLIOTECARIO', 'ADMIN', 'LECTOR'] as Rol[]).map((r) => <SelectItem key={r} value={r}>{NOMBRE_ROL[r]}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          {esLector ? (
            <div className="space-y-2">
              <Label>Lector</Label>
              <Select value={form.dni} onValueChange={elegirLector}>
                <SelectTrigger className="w-full"><SelectValue placeholder="Elige un lector registrado" /></SelectTrigger>
                <SelectContent>
                  {lectores.data?.map((l) => <SelectItem key={l.dni} value={l.dni}>{l.nombre} · {l.dni}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2"><Label htmlFor="nombre">Nombre</Label>
                <Input id="nombre" value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} /></div>
              <div className="space-y-2"><Label htmlFor="usuario">Usuario</Label>
                <Input id="usuario" autoComplete="off" value={form.usuario} onChange={(e) => setForm({ ...form, usuario: e.target.value.toLowerCase().replace(/\s/g, '') })} /></div>
            </div>
          )}
          <div className="space-y-2">
            <Label htmlFor="clave">Contraseña inicial</Label>
            <Input id="clave" type="password" autoComplete="new-password" placeholder="Al menos 6 caracteres" value={form.clave}
              onChange={(e) => setForm({ ...form, clave: e.target.value })} />
          </div>
          <DialogFooter>
            <Button type="submit" disabled={!valido || crear.isPending}>Crear cuenta</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
