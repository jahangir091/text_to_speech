import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import * as api from './client'
import type { AudioFormat, JobStatus, SpeechRequest } from './types'

export const queryKeys = {
  health: ['health'] as const,
  languages: ['languages'] as const,
  voices: (language?: string, gender?: string) => ['voices', language, gender] as const,
  jobs: (status?: JobStatus, cursor?: string) => ['jobs', status, cursor] as const,
}

export function useHealthReady() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: async () => {
      try {
        const r = await api.healthReady()
        return r.status === 'ready'
      } catch {
        return false
      }
    },
    refetchInterval: (q) => (q.state.data === false ? 3000 : 30000),
    retry: false,
  })
}

export function useLanguages() {
  return useQuery({
    queryKey: queryKeys.languages,
    queryFn: api.listLanguages,
    staleTime: 60_000 * 10,
  })
}

export function useVoices(language?: string, gender?: string) {
  return useQuery({
    queryKey: queryKeys.voices(language, gender),
    queryFn: () => api.listVoices({ language, gender }),
    staleTime: 60_000 * 10,
  })
}

export function useJobs(status?: JobStatus, enabled = true) {
  return useQuery({
    queryKey: queryKeys.jobs(status),
    queryFn: () => api.listJobs({ status, limit: 20 }),
    enabled,
    refetchInterval: (q) => {
      if (typeof document !== 'undefined' && document.hidden) return false
      const jobs = q.state.data?.jobs ?? []
      const active = jobs.some((j) => j.status === 'queued' || j.status === 'running')
      return active ? 3000 : false
    },
  })
}

export function useCreateJob() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (args: { body: SpeechRequest & { format?: AudioFormat }; key?: string }) =>
      api.createJob(args.body, args.key),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['jobs'] })
    },
  })
}

export function useDeleteJob() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => api.deleteJob(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['jobs'] })
    },
  })
}