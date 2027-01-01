import { Download, Pause, Play, Volume2 } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { safePlay } from '@/audio/safePlay'
import { usePlayerStore } from '@/audio/playerStore'
import { Button } from '@/components/ui/button'
import { formatTime } from '@/lib/utils'
import { cn } from '@/lib/utils'

export function PlayerBar() {
  const { currentTake, isPlaying, setPlaying, setCurrentTime, currentTime, setMainAudio } = usePlayerStore()
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const [duration, setDuration] = useState(0)

  useEffect(() => {
    setMainAudio(audioRef.current)
    return () => setMainAudio(null)
  }, [setMainAudio])

  useEffect(() => {
    const el = audioRef.current
    if (!el || !currentTake) return
    setPlaying(false)
    el.pause()
    el.src = currentTake.blobUrl
    el.load()
  }, [currentTake, setPlaying])

  const toggle = useCallback(() => {
    const el = audioRef.current
    if (!el || !currentTake) return
    if (el.paused) {
      void safePlay(el).then(() => setPlaying(!el.paused))
    } else {
      el.pause()
      setPlaying(false)
    }
  }, [currentTake, setPlaying])

  const onSeek = (value: number) => {
    const el = audioRef.current
    if (!el) return
    el.currentTime = value
    setCurrentTime(value)
  }

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.code !== 'Space') return
      const t = e.target as HTMLElement
      if (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable) return
      e.preventDefault()
      toggle()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [toggle])

  const total = duration || currentTake?.duration || 0
  const progress = total > 0 ? (currentTime / total) * 100 : 0

  if (!currentTake) {
    return (
      <footer className="border-t border-border bg-card/95 px-4 py-4 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-center gap-2 text-sm text-muted-foreground">
          <Volume2 className="h-4 w-4 opacity-60" aria-hidden />
          Generate speech to hear playback here
        </div>
      </footer>
    )
  }

  return (
    <footer className="border-t border-border bg-card/98 shadow-[0_-4px_24px_rgb(0_0_0/0.06)] backdrop-blur-md dark:shadow-[0_-4px_24px_rgb(0_0_0/0.35)]">
      <audio
        ref={audioRef}
        className="hidden"
        onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
        onLoadedMetadata={(e) => setDuration(e.currentTarget.duration || currentTake.duration)}
        onEnded={() => setPlaying(false)}
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
      />
      <div className="mx-auto max-w-7xl px-4 py-3 sm:py-4">
        <input
          type="range"
          min={0}
          max={total || 1}
          step={0.05}
          value={Math.min(currentTime, total || 0)}
          onChange={(e) => onSeek(Number(e.target.value))}
          className="mb-3 h-1.5 w-full cursor-pointer appearance-none rounded-full bg-muted accent-primary"
          aria-label="Playback position"
        />
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold">{currentTake.label}</p>
            <p className="text-xs text-muted-foreground tabular-nums">
              {formatTime(currentTime)} / {formatTime(total)}
              <span className="mx-2 opacity-40">·</span>
              <span className={cn(isPlaying && 'text-primary')}>{isPlaying ? 'Playing' : 'Paused'}</span>
            </p>
          </div>
          <div className="flex items-center gap-2">
            <div
              className="hidden h-8 w-24 overflow-hidden rounded-md bg-muted sm:flex"
              aria-hidden
              title="Level"
            >
              <div
                className="h-full bg-primary/70 transition-[width] duration-150"
                style={{ width: `${isPlaying ? Math.max(8, progress) : 4}%` }}
              />
            </div>
            <Button type="button" size="icon" variant="primary" aria-label={isPlaying ? 'Pause' : 'Play'} onClick={toggle}>
              {isPlaying ? <Pause className="h-5 w-5" /> : <Play className="h-5 w-5" />}
            </Button>
            <Button
              type="button"
              size="icon"
              variant="outline"
              aria-label="Download audio"
              onClick={() => {
                const a = document.createElement('a')
                a.href = currentTake.blobUrl
                a.download = 'speech.wav'
                a.click()
              }}
            >
              <Download className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </div>
    </footer>
  )
}