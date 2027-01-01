import { create } from 'zustand'
import type { Take } from '@/audio/playerStore'

const MAX = 10

type TakesState = {
  takes: Take[]
  addTake: (take: Take) => void
  clear: () => void
}

export const useTakesStore = create<TakesState>((set) => ({
  takes: [],
  addTake: (take) =>
    set((s) => ({
      takes: [take, ...s.takes].slice(0, MAX).map((t) => {
        if (t.id !== take.id) return t
        return take
      }),
    })),
  clear: () => set({ takes: [] }),
}))