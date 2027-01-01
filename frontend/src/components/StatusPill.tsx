import { useHealthReady } from '@/api/queries'
import { cn } from '@/lib/utils'

export function StatusPill() {
  const { data: ready, isFetching, isError } = useHealthReady()
  const label = isError || ready === false ? 'Starting or offline' : 'Ready'
  const color =
    ready === true ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300' : 'bg-amber-500/15 text-amber-800 dark:text-amber-200'

  return (
    <span
      className={cn('inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium', color)}
      role="status"
      aria-live="polite"
    >
      <span
        className={cn('h-1.5 w-1.5 rounded-full', ready ? 'bg-emerald-500' : 'bg-amber-500', isFetching && 'animate-pulse')}
      />
      {label}
    </span>
  )
}