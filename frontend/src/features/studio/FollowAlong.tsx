import type { WordTimestamp } from '@/api/types'
import { cn } from '@/lib/utils'

export function activeWordIndex(words: WordTimestamp[], time: number): number {
  let lo = 0
  let hi = words.length - 1
  let ans = -1
  while (lo <= hi) {
    const mid = (lo + hi) >> 1
    if (words[mid].start <= time) {
      ans = mid
      lo = mid + 1
    } else {
      hi = mid - 1
    }
  }
  if (ans >= 0 && time <= words[ans].end) return ans
  return -1
}

export function FollowAlong({
  words,
  currentTime,
  onSeek,
}: {
  words: WordTimestamp[]
  currentTime: number
  onSeek: (t: number) => void
}) {
  const active = activeWordIndex(words, currentTime)
  return (
    <p className="flex flex-wrap gap-1.5 rounded-xl border border-border bg-muted/50 p-4 text-sm leading-relaxed">
      {words.map((w, i) => (
        <button
          key={`${i}-${w.text}`}
          type="button"
          className={cn(
            'rounded px-0.5 transition-colors hover:bg-primary/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
            i === active && 'bg-primary text-primary-foreground',
          )}
          onClick={() => onSeek(w.start)}
        >
          {w.text}
        </button>
      ))}
    </p>
  )
}