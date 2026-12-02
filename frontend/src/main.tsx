import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { TooltipProvider } from '@/components/ui/tooltip'
import { Toaster } from '@/components/ui/sonner'
import { SesionProvider } from '@/lib/sesion'
import App from './App'
import './index.css'

const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 15_000, retry: (n, e) => n < 1 && !('status' in e && [401, 403].includes(e.status as number)) } },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <SesionProvider>
          <TooltipProvider delayDuration={150}>
            <App />
            <Toaster position="bottom-right" />
          </TooltipProvider>
        </SesionProvider>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
)
