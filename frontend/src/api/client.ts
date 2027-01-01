import { parseErrorResponse } from './errors'
import type {
  AudioFormat,
  JobOut,
  JobStatus,
  LanguageOut,
  PhonemeChunk,
  SpeechRequest,
  TimestampsResponse,
  VoiceOut,
} from './types'

export type { PhonemeChunk }

const BASE = '/api'

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) throw await parseErrorResponse(res)
  return res.json() as Promise<T>
}

async function blob(res: Response): Promise<Blob> {
  if (!res.ok) throw await parseErrorResponse(res)
  return res.blob()
}

export function healthReady(): Promise<{ status: string }> {
  return fetch(`${BASE}/health/ready`).then((r) => r.json())
}

export function healthLive(): Promise<{ status: string }> {
  return fetch(`${BASE}/health/live`).then((r) => r.json())
}

export function listLanguages(): Promise<LanguageOut[]> {
  return fetch(`${BASE}/v1/languages`).then((r) => json<LanguageOut[]>(r))
}

export function listVoices(params?: { language?: string; gender?: string }): Promise<{ voices: VoiceOut[]; total: number }> {
  const q = new URLSearchParams()
  if (params?.language) q.set('language', params.language)
  if (params?.gender) q.set('gender', params.gender)
  const qs = q.toString()
  return fetch(`${BASE}/v1/voices${qs ? `?${qs}` : ''}`).then((r) =>
    json<{ voices: VoiceOut[]; total: number }>(r),
  )
}

export function voicePreviewUrl(voiceId: string): string {
  return `${BASE}/v1/voices/${encodeURIComponent(voiceId)}/preview`
}

export function jobAudioUrl(jobId: string): string {
  return `${BASE}/v1/jobs/${encodeURIComponent(jobId)}/audio`
}

export async function createSpeech(body: SpeechRequest, signal?: AbortSignal): Promise<Blob> {
  const res = await fetch(`${BASE}/v1/speech`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
  return blob(res)
}

export async function streamSpeech(
  body: SpeechRequest & { format?: 'pcm' | 'wav' },
  signal?: AbortSignal,
): Promise<Response> {
  const res = await fetch(`${BASE}/v1/speech/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...body, format: body.format ?? 'pcm' }),
    signal,
  })
  if (!res.ok) throw await parseErrorResponse(res)
  return res
}

export function speechTimestamps(body: SpeechRequest, signal?: AbortSignal): Promise<TimestampsResponse> {
  return fetch(`${BASE}/v1/speech/timestamps`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  }).then((r) => json<TimestampsResponse>(r))
}

export function phonemes(body: SpeechRequest, signal?: AbortSignal): Promise<{ chunks: PhonemeChunk[] }> {
  return fetch(`${BASE}/v1/phonemes`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  }).then((r) => json<{ chunks: PhonemeChunk[] }>(r))
}

export function createJob(
  body: SpeechRequest & { format?: AudioFormat },
  idempotencyKey?: string,
): Promise<JobOut> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (idempotencyKey) headers['Idempotency-Key'] = idempotencyKey
  return fetch(`${BASE}/v1/jobs`, { method: 'POST', headers, body: JSON.stringify(body) }).then((r) =>
    json<JobOut>(r),
  )
}

export function listJobs(params?: {
  status?: JobStatus
  limit?: number
  cursor?: string
}): Promise<{ jobs: JobOut[]; next_cursor: string | null }> {
  const q = new URLSearchParams()
  if (params?.status) q.set('status', params.status)
  if (params?.limit) q.set('limit', String(params.limit))
  if (params?.cursor) q.set('cursor', params.cursor)
  const qs = q.toString()
  return fetch(`${BASE}/v1/jobs${qs ? `?${qs}` : ''}`).then((r) =>
    json<{ jobs: JobOut[]; next_cursor: string | null }>(r),
  )
}

export function getJob(id: string): Promise<JobOut> {
  return fetch(`${BASE}/v1/jobs/${encodeURIComponent(id)}`).then((r) => json<JobOut>(r))
}

export async function deleteJob(id: string): Promise<void> {
  const res = await fetch(`${BASE}/v1/jobs/${encodeURIComponent(id)}`, { method: 'DELETE' })
  if (!res.ok) throw await parseErrorResponse(res)
}