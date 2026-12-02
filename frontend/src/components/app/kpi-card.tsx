import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'

export function KpiCard({ label, value, suffix = '', hint, loading, tono }: {
  label: string
  value?: number
  suffix?: string
  hint?: string
  loading?: boolean
  tono?: 'alerta' | 'bien'
}) {
  return (
    <div className="space-y-2 border-l border-border pl-5">
      <p className="text-sm text-muted-foreground">{label}</p>
      {loading ? (
        <Skeleton className="h-11 w-24" />
      ) : (
        <p className={cn('font-heading text-[2.6rem] leading-none font-semibold tabular-nums tracking-tight',
          tono === 'alerta' && value ? 'text-destructive' : '', tono === 'bien' && 'text-primary')}>
          {value?.toLocaleString('es-PE') ?? '—'}
          {suffix && <span className="ml-1 text-xl font-medium text-muted-foreground">{suffix}</span>}
        </p>
      )}
      {hint && <p className="text-sm text-muted-foreground">{hint}</p>}
    </div>
  )
}
