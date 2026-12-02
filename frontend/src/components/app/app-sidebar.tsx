import { Link, NavLink, useLocation } from 'react-router-dom'
import type { LucideIcon } from 'lucide-react'
import { AlarmClock, BookOpen, BookOpenCheck, KeyRound, LayoutDashboard, LogOut, Undo2, Users } from 'lucide-react'
import {
  Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarGroupContent, SidebarHeader,
  SidebarMenu, SidebarMenuBadge, SidebarMenuButton, SidebarMenuItem, SidebarRail,
} from '@/components/ui/sidebar'
import { Iniciales } from '@/components/app/estado'
import { Marca } from '@/components/sitio/marca'
import { useIndicadores } from '@/lib/consultas'
import { NOMBRE_ROL, useSesion } from '@/lib/sesion'

interface Item { to: string; label: string; icon: LucideIcon; soloAdmin?: boolean }

export const NAV: Item[] = [
  { to: '/app', label: 'Panel', icon: LayoutDashboard },
  { to: '/app/loans', label: 'Préstamos', icon: BookOpenCheck },
  { to: '/app/returns', label: 'Devoluciones', icon: Undo2 },
  { to: '/app/overdue', label: 'Vencidos', icon: AlarmClock },
  { to: '/app/catalog', label: 'Catálogo', icon: BookOpen },
  { to: '/app/readers', label: 'Lectores', icon: Users },
  { to: '/app/accounts', label: 'Cuentas', icon: KeyRound, soloAdmin: true },
]

export function AppSidebar() {
  const { pathname } = useLocation()
  const { data } = useIndicadores()
  const { cuenta, salir } = useSesion()
  const items = NAV.filter((i) => !i.soloAdmin || cuenta?.rol === 'ADMIN')

  return (
    <Sidebar collapsible="icon">
      <SidebarHeader className="px-3 pt-5 pb-4">
        <Link to="/" className="rounded-xl px-1 focus-visible:ring-2 focus-visible:ring-ring">
          <Marca compacta />
        </Link>
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupContent>
            <SidebarMenu className="gap-1">
              {items.map((item) => {
                const activo = item.to === '/app' ? pathname === '/app' : pathname.startsWith(item.to)
                return (
                  <SidebarMenuItem key={item.to}>
                    <SidebarMenuButton asChild isActive={activo} tooltip={item.label}>
                      <NavLink to={item.to}>
                        <item.icon />
                        <span>{item.label}</span>
                      </NavLink>
                    </SidebarMenuButton>
                    {item.to === '/app/overdue' && !!data?.vencidos && (
                      <SidebarMenuBadge className="text-destructive">{data.vencidos}</SidebarMenuBadge>
                    )}
                  </SidebarMenuItem>
                )
              })}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>
      <SidebarFooter className="p-3">
        {cuenta && (
          <div className="flex items-center gap-3 rounded-xl p-2 group-data-[collapsible=icon]:p-0">
            <Iniciales nombre={cuenta.nombre} className="size-9" />
            <div className="min-w-0 flex-1 leading-tight group-data-[collapsible=icon]:hidden">
              <p className="truncate text-sm font-medium">{cuenta.nombre}</p>
              <p className="truncate text-xs text-muted-foreground">{NOMBRE_ROL[cuenta.rol]}</p>
            </div>
            <button
              onClick={salir}
              className="rounded-lg p-2 text-muted-foreground transition-colors hover:bg-sidebar-accent hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring group-data-[collapsible=icon]:hidden"
              aria-label="Cerrar sesión"
              title="Cerrar sesión"
            >
              <LogOut className="size-[1.1rem]" />
            </button>
          </div>
        )}
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  )
}
