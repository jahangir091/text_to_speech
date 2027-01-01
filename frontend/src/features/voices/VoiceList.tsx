import { Play, Star } from 'lucide-react'
import { useMemo } from 'react'
import { toast } from 'sonner'
import type { VoiceOut } from '@/api/types'
import { voicePreviewUrl } from '@/api/client'
import { userMessage } from '@/api/errors'
import { safePlay } from '@/audio/safePlay'
import { stopPreview, usePlayerStore } from '@/audio/playerStore'
import { Button } from '@/components/ui/button'
import { useFavoritesStore } from '@/features/voices/favoritesStore'
import { cn } from '@/lib/utils'

function initials(name: string) {
  return name
    .split(/\s+/)
    .map((w) => w[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()
}

type Props = {
  voices: VoiceOut[]
  selected?: string
  onSelect?: (v: VoiceOut) => void
  blendMode?: boolean
  blendSelected?: string[]
  onBlendToggle?: (v: VoiceOut) => void
  showUseButton?: boolean
  onUse?: (v: VoiceOut) => void
}

export function VoiceList({
  voices,
  selected,
  onSelect,
  blendMode,
  blendSelected = [],
  onBlendToggle,
  showUseButton,
  onUse,
}: Props) {
  const { toggle, isFavorite } = useFavoritesStore()
  const setPreview = usePlayerStore((s) => s.setPreviewAudio)

  const sorted = useMemo(() => {
    return [...voices].sort((a, b) => {
      const af = isFavorite(a.id) ? 0 : 1
      const bf = isFavorite(b.id) ? 0 : 1
      if (af !== bf) return af - bf
      return a.display_name.localeCompare(b.display_name)
    })
  }, [voices, isFavorite])

  const playPreview = async (id: string) => {
    stopPreview()
    try {
      const res = await fetch(voicePreviewUrl(id))
      if (!res.ok) throw new Error('Preview failed')
      const blob = await res.blob()
      if (!blob.size) throw new Error('Empty preview')
      const audio = new Audio(URL.createObjectURL(blob))
      audio.addEventListener('ended', () => URL.revokeObjectURL(audio.src))
      setPreview(audio)
      await safePlay(audio)
    } catch (e) {
      toast.error(userMessage(e))
    }
  }

  return (
    <ul className="flex flex-col gap-1" role="listbox" aria-label="Voices">
      {sorted.map((v) => {
        const active = blendMode ? blendSelected.includes(v.id) : selected === v.id || selected?.split(',').includes(v.id)
        return (
          <li key={v.id} className="flex items-center gap-2">
            <button
              type="button"
              role="option"
              aria-selected={active}
              onClick={() => (blendMode ? onBlendToggle?.(v) : onSelect?.(v))}
              className={cn(
                'flex min-w-0 flex-1 cursor-pointer items-center gap-3 rounded-xl border border-transparent px-3 py-3 text-left text-sm transition-colors duration-200 hover:border-border hover:bg-accent/80',
                active && 'border-primary/50 bg-accent shadow-sm',
              )}
            >
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary/15 text-xs font-semibold text-primary">
                {initials(v.display_name)}
              </span>
              <span className="min-w-0 flex-1">
                <span className="block truncate font-medium">{v.display_name}</span>
                <span className="block truncate text-xs text-muted-foreground">
                  {v.language_name} · {v.gender}
                </span>
              </span>
            </button>
            <Button
              type="button"
              size="icon"
              variant="ghost"
              aria-label={isFavorite(v.id) ? 'Remove favourite' : 'Add favourite'}
              onClick={() => toggle(v.id)}
            >
              <Star className={cn('h-4 w-4', isFavorite(v.id) && 'fill-amber-400 text-amber-400')} />
            </Button>
            <Button
              type="button"
              size="icon"
              variant="outline"
              aria-label={`Preview ${v.display_name}`}
              onClick={() => void playPreview(v.id)}
            >
              <Play className="h-4 w-4" />
            </Button>
            {showUseButton ? (
              <Button type="button" size="sm" variant="secondary" onClick={() => onUse?.(v)}>
                Use
              </Button>
            ) : null}
          </li>
        )
      })}
    </ul>
  )
}