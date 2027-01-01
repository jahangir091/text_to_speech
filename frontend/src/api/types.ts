export type AudioFormat = 'mp3' | 'wav' | 'flac' | 'opus' | 'pcm'
export type StreamFormat = 'wav' | 'pcm'
export type JobStatus = 'queued' | 'running' | 'succeeded' | 'failed'

export interface SpeechRequest {
  text: string
  voice?: string
  language?: string | null
  speed?: number
  format?: AudioFormat
}

export interface WordTimestamp {
  text: string
  start: number
  end: number
}

export interface TimestampsResponse {
  format: AudioFormat
  sample_rate: number
  duration: number
  audio_base64: string
  words: WordTimestamp[]
}

export interface PhonemeChunk {
  graphemes: string
  phonemes: string
}

export interface VoiceOut {
  id: string
  display_name: string
  gender: 'female' | 'male'
  language_code: string
  language_name: string
}

export interface LanguageOut {
  code: string
  name: string
  aliases: string[]
  available: boolean
  supports_timestamps: boolean
  unavailable_reason: string | null
}

export interface JobOut {
  id: string
  status: JobStatus
  created_at: string
  updated_at: string
  progress: number
  error: string | null
  format: AudioFormat
  voice: string
  language: string | null
  text_length: number
  text_preview: string
  speed: number
  audio_url: string | null
}

export interface ProblemDetails {
  type?: string
  title?: string
  status?: number
  detail?: string
  code?: string
  request_id?: string
  errors?: { loc: (string | number)[]; msg: string; type: string }[]
}