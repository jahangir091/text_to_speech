import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { AudioFormat } from '@/api/types'

const SPEECH_MAX = 5000
const JOB_MAX = 100_000

export type DraftState = {
  text: string
  voice: string
  speed: number
  format: AudioFormat
  followAlong: boolean
  blendMode: boolean
  blendVoices: string[]
  setText: (t: string) => void
  setVoice: (v: string) => void
  setSpeed: (s: number) => void
  setFormat: (f: AudioFormat) => void
  setFollowAlong: (v: boolean) => void
  setBlendMode: (v: boolean) => void
  toggleBlendVoice: (id: string, lang: string) => void
  resolvedVoice: () => string
  charLimit: () => number
  isLongForm: () => boolean
}

export const useDraftStore = create<DraftState>()(
  persist(
    (set, get) => ({
      text: 'Kokoro is an open-weight text-to-speech model with 82 million parameters.',
      voice: 'af_heart',
      speed: 1,
      format: 'mp3',
      followAlong: false,
      blendMode: false,
      blendVoices: [],
      setText: (text) => set({ text }),
      setVoice: (voice) => set({ voice, blendMode: false, blendVoices: [] }),
      setSpeed: (speed) => set({ speed }),
      setFormat: (format) => set({ format }),
      setFollowAlong: (followAlong) => set({ followAlong }),
      setBlendMode: (blendMode) => set({ blendMode, blendVoices: blendMode ? [get().voice] : [] }),
      toggleBlendVoice: (id, _lang) => {
        const cur = get().blendVoices
        if (cur.includes(id)) {
          const next = cur.filter((v) => v !== id)
          set({ blendVoices: next, voice: next[0] ?? get().voice })
        } else if (cur.length < 4) {
          const next = [...cur, id]
          set({ blendVoices: next, voice: next.join(',') })
        }
      },
      resolvedVoice: () => {
        const s = get()
        if (s.blendMode && s.blendVoices.length) return s.blendVoices.join(',')
        return s.voice
      },
      charLimit: () => (get().text.length > SPEECH_MAX ? JOB_MAX : SPEECH_MAX),
      isLongForm: () => get().text.length > SPEECH_MAX,
    }),
    { name: 'kokoro-studio-draft' },
  ),
)