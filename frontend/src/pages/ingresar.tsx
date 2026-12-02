import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { ArrowLeft, Eye, EyeOff } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Marca } from '@/components/sitio/marca'
import { inicioDe, useSesion } from '@/lib/sesion'

export default function Ingresar() {
  const { cuenta, ingresar } = useSesion()
  const navegar = useNavigate()
  const desde = (useLocation().state as { desde?: string } | null)?.desde
  const [usuario, setUsuario] = useState('')
  const [clave, setClave] = useState('')
  const [ver, setVer] = useState(false)
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  if (cuenta) return <Navigate to={inicioDe(cuenta.rol)} replace />

  const enviar = async (e: React.FormEvent) => {
    e.preventDefault()
    setEnviando(true)
    setError('')
    try {
      const c = await ingresar(usuario.trim(), clave)
      const destino = desde && (c.rol !== 'LECTOR') === desde.startsWith('/app') ? desde : inicioDe(c.rol)
      navegar(destino, { replace: true })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo iniciar sesión')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="flex min-h-full flex-col px-5 py-6 md:px-8">
      <div className="mx-auto flex w-full max-w-6xl items-center justify-between">
        <Link to="/" aria-label="BiblioVES, inicio"><Marca /></Link>
        <Link to="/" className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-muted-foreground hover:text-foreground">
          <ArrowLeft className="size-4" /> Catálogo
        </Link>
      </div>

      <main className="flex flex-1 items-center justify-center py-12">
        <form onSubmit={enviar} className="w-full max-w-md space-y-8">
          <div className="space-y-3">
            <h1 className="text-4xl font-semibold md:text-5xl">Ingresa</h1>
            <p className="text-lg text-muted-foreground">Personal de la biblioteca y lectores con cuenta.</p>
          </div>

          <div className="space-y-5">
            <div className="space-y-2">
              <Label htmlFor="usuario" className="text-base">Usuario o DNI</Label>
              <Input id="usuario" autoComplete="username" autoFocus value={usuario} onChange={(e) => setUsuario(e.target.value)} className="h-13 text-lg" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="clave" className="text-base">Contraseña</Label>
              <div className="relative">
                <Input id="clave" type={ver ? 'text' : 'password'} autoComplete="current-password" value={clave}
                  onChange={(e) => setClave(e.target.value)} className="h-13 pr-13 text-lg" />
                <button type="button" onClick={() => setVer(!ver)} aria-label={ver ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                  className="absolute top-1/2 right-2 -translate-y-1/2 rounded-lg p-2.5 text-muted-foreground hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
                  {ver ? <EyeOff className="size-5" /> : <Eye className="size-5" />}
                </button>
              </div>
            </div>
            {error && <p role="alert" className="text-destructive">{error}</p>}
          </div>

          <Button type="submit" size="lg" className="w-full" disabled={!usuario.trim() || !clave || enviando}>
            {enviando ? 'Ingresando…' : 'Ingresar'}
          </Button>
          <p className="text-muted-foreground">¿No tienes cuenta? Pídela en el mostrador de la biblioteca con tu DNI.</p>
        </form>
      </main>
    </div>
  )
}
