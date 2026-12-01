import type { LucideIcon } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'

/** Un número con su icono y una pista debajo. `tono` resalta lo que requiere atención. */
export function KpiCard({ label, value, suffix = '', icon: Icon, hint, loading, tono }: {
  label: string
  value?: number
  suffix?: string
  icon?: LucideIcon
  hint?: string
  loading?: boolean
  tono?: 'alerta' | 'bien'
}) {
  return (
    <Card className="h-full gap-3 py-4 shadow-none">
      <CardContent className="space-y-2 px-4">
        <div className="flex items-center justify-between gap-2 text-sm text-muted-foreground">
          <span className="truncate">{label}</span>
          {Icon && <Icon className={cn('size-4 shrink-0 opacity-60', tono === 'alerta' && 'text-destructive opacity-100')} aria-hidden />}
        </div>
        {loading ? (
          <Skeleton className="h-8 w-20" />
        ) : (
          <div className={cn('text-3xl font-semibold tabular-nums tracking-tight', tono === 'alerta' && value ? 'text-destructive' : '', tono === 'bien' && 'text-emerald-300')}>
            {value?.toLocaleString('es-PE') ?? '—'}
            {suffix && <span className="ml-0.5 text-lg text-muted-foreground">{suffix}</span>}
          </div>
        )}
        <div className="min-h-4 text-xs text-muted-foreground">{hint}</div>
      </CardContent>
    </Card>
  )
}
