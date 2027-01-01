import { Download, Pause, Play } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { safePlay } from '@/audio/safePlay'
import { usePlayerStore } from '@/audio/playerStore'
import { Button } from '@/components/ui/button'
import { formatTime } from '@/lib/utils'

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

  if (!currentTake) {
    return (
      <footer className="border-t bg-card/80 px-4 py-3 text-center text-xs text-muted-foreground backdrop-blur">
        Generate speech to see the player
      </footer>
    )
  }

  return (
    <footer className="border-t bg-card/95 px-4 py-3 backdrop-blur">
      <audio
        ref={audioRef}
        className="hidden"
        onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
        onLoadedMetadata={(e) => setDuration(e.currentTarget.duration || currentTake.duration)}
        onEnded={() => setPlaying(false)}
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
      />
      <div className="mx-auto flex max-w-6xl flex-col gap-2 sm:flex-row sm:items-center">
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium">{currentTake.label}</p>
          <p className="text-xs text-muted-foreground tabular-nums">
            {formatTime(currentTime)} / {formatTime(duration || currentTake.duration)}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button type="button" size="icon" variant="secondary" aria-label={isPlaying ? 'Pause' : 'Play'} onClick={toggle}>
            {isPlaying ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
          </Button>
          <Button
            type="button"
            size="icon"
            variant="outline"
            aria-label="Download"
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
    </footer>
  )
}