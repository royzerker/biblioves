import { cn } from '@/lib/utils'

export function Marca({ compacta, className }: { compacta?: boolean; className?: string }) {
  return (
    <span className={cn('flex items-center gap-3', className)}>
      <svg viewBox="0 0 32 32" className="size-9 shrink-0" aria-hidden>
        <rect width="32" height="32" rx="10" fill="var(--primary)" />
        <rect x="8" y="9" width="4" height="15" rx="1.5" fill="var(--primary-foreground)" />
        <rect x="14" y="7" width="4" height="17" rx="1.5" fill="var(--primary-foreground)" />
        <rect x="20.5" y="9.5" width="4" height="15" rx="1.5" transform="rotate(-14 22.5 17)" fill="var(--primary-foreground)" />
      </svg>
      <span className={cn('leading-tight', compacta && 'group-data-[collapsible=icon]:hidden')}>
        <span className="block font-heading text-lg font-semibold tracking-tight">BiblioVES</span>
        {!compacta && <span className="block text-xs text-muted-foreground">Biblioteca Mario Vargas Llosa</span>}
      </span>
    </span>
  )
}
