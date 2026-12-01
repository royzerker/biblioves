import { NavLink, useLocation } from 'react-router-dom'
import type { LucideIcon } from 'lucide-react'
import { AlarmClock, BookOpen, BookOpenCheck, LayoutDashboard, Library, Undo2, Users } from 'lucide-react'
import {
  Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarGroupContent, SidebarGroupLabel, SidebarHeader,
  SidebarMenu, SidebarMenuBadge, SidebarMenuButton, SidebarMenuItem, SidebarRail,
} from '@/components/ui/sidebar'
import { useIndicadores } from '@/lib/consultas'

interface Item { to: string; label: string; icon: LucideIcon }

// El trabajo diario del mostrador primero; el panel resume los números.
export const NAV: Item[] = [
  { to: '/', label: 'Panel', icon: LayoutDashboard },
  { to: '/prestamos', label: 'Préstamos', icon: BookOpenCheck },
  { to: '/devoluciones', label: 'Devoluciones', icon: Undo2 },
  { to: '/vencidos', label: 'Vencidos', icon: AlarmClock },
  { to: '/catalogo', label: 'Catálogo', icon: BookOpen },
  { to: '/lectores', label: 'Lectores', icon: Users },
]

export function AppSidebar() {
  const { pathname } = useLocation()
  const { data } = useIndicadores()

  return (
    <Sidebar collapsible="icon">
      <SidebarHeader>
        <div className="flex items-center gap-2.5 px-1 py-1.5">
          <div className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-[var(--glow)]">
            <Library className="size-5" aria-hidden />
          </div>
          <div className="min-w-0 leading-tight group-data-[collapsible=icon]:hidden">
            <div className="font-semibold tracking-tight">BiblioVES</div>
            <div className="truncate text-xs text-muted-foreground">Biblioteca Mario Vargas Llosa</div>
          </div>
        </div>
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Mostrador</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              {NAV.map((item) => {
                const activo = item.to === '/' ? pathname === '/' : pathname.startsWith(item.to)
                return (
                  <SidebarMenuItem key={item.to}>
                    <SidebarMenuButton asChild isActive={activo} tooltip={item.label}>
                      <NavLink to={item.to}>
                        <item.icon />
                        <span>{item.label}</span>
                      </NavLink>
                    </SidebarMenuButton>
                    {item.to === '/vencidos' && !!data?.vencidos && (
                      <SidebarMenuBadge className="bg-destructive/15 text-destructive">{data.vencidos}</SidebarMenuBadge>
                    )}
                  </SidebarMenuItem>
                )
              })}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>
      <SidebarFooter>
        <p className="px-2 pb-1 text-xs text-muted-foreground group-data-[collapsible=icon]:hidden">
          Villa El Salvador · Lima
        </p>
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  )
}
