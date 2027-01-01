import { describe, expect, it } from 'vitest'
import { ApiError, userMessage } from './errors'

describe('userMessage', () => {
  it('maps unauthorized', () => {
    const err = new ApiError({ status: 401, code: 'unauthorized', detail: 'bad' })
    expect(userMessage(err)).toContain('.env.local')
  })
})