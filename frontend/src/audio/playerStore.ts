import { create } from 'zustand'
import type { WordTimestamp } from '@/api/types'
import { safePlay } from '@/audio/safePlay'

export type Take = {
  id: string
  label: string
  voice: string
  blobUrl: string
  duration: number
  words?: WordTimestamp[]
}

type PlayerState = {
  currentTake: Take | null
  isPlaying: boolean
  currentTime: number
  mainAudio: HTMLAudioElement | null
  setTake: (take: Take | null) => void
  setPlaying: (v: boolean) => void
  setCurrentTime: (t: number) => void
  setMainAudio: (el: HTMLAudioElement | null) => void
  seekMain: (time: number) => void
  previewAudio: HTMLAudioElement | null
  setPreviewAudio: (el: HTMLAudioElement | null) => void
}

export const usePlayerStore = create<PlayerState>((set, get) => ({
  currentTake: null,
  isPlaying: false,
  currentTime: 0,
  mainAudio: null,
  setTake: (take) => set({ currentTake: take, currentTime: 0, isPlaying: false }),
  setPlaying: (isPlaying) => set({ isPlaying }),
  setCurrentTime: (currentTime) => set({ currentTime }),
  setMainAudio: (mainAudio) => set({ mainAudio }),
  seekMain: (time) => {
    set({ currentTime: time })
    const el = get().mainAudio
    if (!el) return
    el.currentTime = time
    void safePlay(el)
    set({ isPlaying: !el.paused })
  },
  previewAudio: null,
  setPreviewAudio: (previewAudio) => set({ previewAudio }),
}))

export function stopPreview() {
  const el = usePlayerStore.getState().previewAudio
  if (el) {
    el.pause()
    el.src = ''
  }
  usePlayerStore.getState().setPreviewAudio(null)
}