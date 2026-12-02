import { Outlet, useLocation } from 'react-router-dom'
import { SidebarInset, SidebarProvider, SidebarTrigger } from '@/components/ui/sidebar'
import { AppSidebar, NAV } from './app-sidebar'

export function AppLayout() {
  const { pathname } = useLocation()
  const actual = [...NAV].reverse().find((i) => (i.to === '/app' ? pathname === '/app' : pathname.startsWith(i.to)))

  return (
    <SidebarProvider>
      <AppSidebar />
      <SidebarInset>
        <header className="flex h-16 shrink-0 items-center gap-3 px-5 md:hidden">
          <SidebarTrigger className="-ml-1" />
          <span className="truncate font-medium">{actual?.label}</span>
        </header>
        <main className="mx-auto w-full max-w-7xl flex-1 space-y-8 px-5 py-6 md:px-10 md:py-12">
          <Outlet />
        </main>
      </SidebarInset>
    </SidebarProvider>
  )
}
