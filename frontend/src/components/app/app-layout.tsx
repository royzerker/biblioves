import { Outlet, useLocation } from 'react-router-dom'
import { Database, FlaskConical } from 'lucide-react'
import { SidebarInset, SidebarProvider, SidebarTrigger } from '@/components/ui/sidebar'
import { Separator } from '@/components/ui/separator'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { useEstado } from '@/lib/consultas'
import { cn } from '@/lib/utils'
import { AppSidebar, NAV } from './app-sidebar'

export function AppLayout() {
  const { pathname } = useLocation()
  const actual = NAV.find((i) => (i.to === '/' ? pathname === '/' : pathname.startsWith(i.to)))

  return (
    <SidebarProvider>
      <AppSidebar />
      <SidebarInset>
        <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
          <SidebarTrigger className="-ml-1" />
          <Separator orientation="vertical" className="mr-2 data-[orientation=vertical]:h-4" />
          <span className="min-w-0 truncate text-sm font-medium">{actual?.label}</span>
          <div className="ml-auto shrink-0">
            <Conexion />
          </div>
        </header>
        <main className="mx-auto w-full max-w-7xl flex-1 space-y-6 p-4 md:p-6">
          <Outlet />
        </main>
      </SidebarInset>
    </SidebarProvider>
  )
}

/** Indica si los datos vienen de PostgreSQL o del modo demo en memoria. */
function Conexion() {
  const { data, isError } = useEstado()
  const enLinea = data?.base_de_datos
  const Icono = enLinea ? Database : FlaskConical
  const texto = isError ? 'Sin conexión con la API' : !data ? 'Conectando…' : enLinea ? 'PostgreSQL' : 'Modo demo'
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span
          className={cn(
            'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium',
            isError && 'border-destructive/40 text-destructive',
            enLinea && 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
            data && !enLinea && 'border-amber-500/30 bg-amber-500/10 text-amber-300',
          )}
        >
          <Icono className="size-3.5" aria-hidden />
          {texto}
        </span>
      </TooltipTrigger>
      <TooltipContent>
        {data ? `${data.repositorio} · ${data.libros} libros · ${data.lectores} lectores` : 'Verifica que el backend esté en marcha'}
      </TooltipContent>
    </Tooltip>
  )
}
