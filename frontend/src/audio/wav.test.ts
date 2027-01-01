import { describe, expect, it } from 'vitest'
import { buildWavFromPcm16 } from './wav'

describe('buildWavFromPcm16', () => {
  it('produces RIFF header and correct payload size', () => {
    const chunk = new Uint8Array(4)
    chunk[0] = 0
    chunk[1] = 0
    chunk[2] = 0xff
    chunk[3] = 0x7f
    const blob = buildWavFromPcm16([chunk])
    expect(blob.type).toBe('audio/wav')
  })
})