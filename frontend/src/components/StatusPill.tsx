import { useHealthReady } from '@/api/queries'
import { cn } from '@/lib/utils'

export function StatusPill() {
  const { data: ready, isFetching, isError } = useHealthReady()
  const label = isError || ready === false ? 'Offline' : 'API ready'
  const color =
    ready === true
      ? 'border-primary/30 bg-primary/10 text-primary'
      : 'border-amber-500/30 bg-amber-500/10 text-amber-800 dark:text-amber-200'

  return (
    <span
      className={cn(
        'hidden items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium sm:inline-flex',
        color,
      )}
      role="status"
      aria-live="polite"
    >
      <span
        className={cn('h-1.5 w-1.5 rounded-full', ready ? 'bg-primary' : 'bg-amber-500', isFetching && 'animate-pulse')}
        aria-hidden
      />
      {label}
    </span>
  )
}