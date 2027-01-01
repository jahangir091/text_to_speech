import { describe, expect, it } from 'vitest'
import { activeWordIndex } from './FollowAlong'

describe('activeWordIndex', () => {
  const words = [
    { text: 'Hello', start: 0, end: 0.3 },
    { text: 'world', start: 0.3, end: 0.6 },
  ]

  it('finds word at time', () => {
    expect(activeWordIndex(words, 0.1)).toBe(0)
    expect(activeWordIndex(words, 0.35)).toBe(1)
  })

  it('returns -1 before first word', () => {
    expect(activeWordIndex(words, -1)).toBe(-1)
  })
})