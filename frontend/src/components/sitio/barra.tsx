import { useEffect, useState, type ReactNode } from 'react'
import { cn } from '@/lib/utils'

export function Barra({ children, ancho = 'max-w-6xl' }: { children: ReactNode; ancho?: string }) {
  const [bajo, setBajo] = useState(false)
  useEffect(() => {
    const revisar = () => setBajo(window.scrollY > 8)
    revisar()
    window.addEventListener('scroll', revisar, { passive: true })
    return () => window.removeEventListener('scroll', revisar)
  }, [])

  return (
    <header className={cn('sticky top-0 z-40 border-b transition-[background-color,border-color,backdrop-filter] duration-300',
      bajo ? 'border-border bg-background/80 backdrop-blur-xl' : 'border-transparent bg-transparent')}>
      <div className={cn('mx-auto flex items-center justify-between gap-4 px-5 transition-[padding] duration-300 md:px-8', ancho, bajo ? 'py-3' : 'py-5')}>
        {children}
      </div>
    </header>
  )
}
