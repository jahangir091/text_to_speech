import { Download, Library, Play, Trash2 } from 'lucide-react'
import { useRef, useState } from 'react'
import { toast } from 'sonner'
import * as api from '@/api/client'
import { jobAudioUrl } from '@/api/client'
import { userMessage } from '@/api/errors'
import { useDeleteJob, useJobs } from '@/api/queries'
import type { JobOut, JobStatus } from '@/api/types'
import { usePlayerStore } from '@/audio/playerStore'
import { EmptyState } from '@/components/EmptyState'
import { PageHeader } from '@/components/PageHeader'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Dialog, DialogContent, DialogTrigger } from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { Progress } from '@/components/ui/progress'
import { Select, SelectContent, SelectItem, SelectTrigger } from '@/components/ui/select'

function statusVariant(status: JobStatus): 'default' | 'secondary' | 'outline' {
  if (status === 'succeeded') return 'default'
  if (status === 'failed') return 'outline'
  return 'secondary'
}

function JobRow({ job, onDelete }: { job: JobOut; onDelete: () => void }) {
  const setTake = usePlayerStore((s) => s.setTake)
  const blobUrlRef = useRef<string | null>(null)
  const canPlay = job.status === 'succeeded' && job.format !== 'pcm'

  const play = async () => {
    if (!canPlay) return
    try {
      const res = await fetch(jobAudioUrl(job.id))
      if (!res.ok) throw new Error('Could not load job audio')
      const blob = await res.blob()
      if (!blob.size) throw new Error('Empty audio')
      if (blobUrlRef.current) URL.revokeObjectURL(blobUrlRef.current)
      const url = URL.createObjectURL(blob)
      blobUrlRef.current = url
      setTake({
        id: job.id,
        label: job.text_preview,
        voice: job.voice,
        blobUrl: url,
        duration: job.text_length / 12,
      })
    } catch (e) {
      toast.error(userMessage(e))
    }
  }

  const download = async () => {
    if (job.status !== 'succeeded') return
    try {
      const res = await fetch(jobAudioUrl(job.id))
      if (!res.ok) throw new Error('Download failed')
      const blob = await res.blob()
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      const ext = job.format === 'opus' ? 'ogg' : job.format === 'pcm' ? 'raw' : job.format
      a.download = `job-${job.id.slice(0, 8)}.${ext}`
      a.click()
    } catch (e) {
      toast.error(userMessage(e))
    }
  }

  return (
    <li className="rounded-xl border border-border bg-card p-5 shadow-[var(--shadow-sm)] transition-shadow duration-200 hover:shadow-[var(--shadow-md)]">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0 flex-1 space-y-3">
          <p className="line-clamp-3 text-sm leading-relaxed text-foreground">{job.text_preview}</p>
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <Badge variant={statusVariant(job.status)} className="capitalize">
              {job.status}
            </Badge>
            <Badge variant="outline">{job.voice}</Badge>
            <span className="tabular-nums">{job.speed}×</span>
            <span>{new Date(job.created_at).toLocaleString()}</span>
          </div>
          {job.status === 'running' || job.status === 'queued' ? (
            <Progress value={job.progress * 100} aria-label="Job progress" />
          ) : null}
          {job.error ? <p className="text-xs text-destructive">{job.error}</p> : null}
          {job.format === 'pcm' && job.status === 'succeeded' ? (
            <p className="text-xs text-muted-foreground">PCM files are download-only in the browser.</p>
          ) : null}
        </div>
        <div className="flex shrink-0 gap-2">
          <Button type="button" size="icon" variant="primary" disabled={!canPlay} aria-label="Play job audio" onClick={() => void play()}>
            <Play className="h-4 w-4" />
          </Button>
          <Button
            type="button"
            size="icon"
            variant="outline"
            disabled={job.status !== 'succeeded'}
            aria-label="Download job audio"
            onClick={() => void download()}
          >
            <Download className="h-4 w-4" />
          </Button>
          <Dialog>
            <DialogTrigger asChild>
              <Button type="button" size="icon" variant="ghost" aria-label="Delete job">
                <Trash2 className="h-4 w-4" />
              </Button>
            </DialogTrigger>
            <DialogContent className="space-y-4">
              <p className="text-sm leading-relaxed">Delete this job and its audio file? This cannot be undone.</p>
              <Button variant="destructive" onClick={onDelete}>
                Delete job
              </Button>
            </DialogContent>
          </Dialog>
        </div>
      </div>
    </li>
  )
}

export function LibraryPage() {
  const [status, setStatus] = useState<JobStatus | 'all'>('all')
  const st = status === 'all' ? undefined : status
  const { data, isLoading, isError } = useJobs(st, true)
  const del = useDeleteJob()
  const [cursor, setCursor] = useState<string | null>(null)
  const [extra, setExtra] = useState<JobOut[]>([])
  const [loadingMore, setLoadingMore] = useState(false)

  const jobs = [...(data?.jobs ?? []), ...extra.filter((e) => !(data?.jobs ?? []).some((j) => j.id === e.id))]

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Library"
        description="Track long-form synthesis jobs. Finished audio is removed automatically after 24 hours on the server."
      />

      <Card>
        <CardContent className="flex flex-wrap items-end gap-4 pt-6">
          <div className="min-w-[200px] flex-1 space-y-2">
            <Label>Status</Label>
            <Select value={status} onValueChange={(v) => setStatus(v as JobStatus | 'all')}>
              <SelectTrigger aria-label="Filter by job status">
                <span className="capitalize">{status === 'all' ? 'All statuses' : status}</span>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All statuses</SelectItem>
                <SelectItem value="queued">Queued</SelectItem>
                <SelectItem value="running">Running</SelectItem>
                <SelectItem value="succeeded">Succeeded</SelectItem>
                <SelectItem value="failed">Failed</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {isLoading ? (
        <p className="text-sm text-muted-foreground">Loading jobs…</p>
      ) : isError ? (
        <EmptyState
          icon={Library}
          title="Could not load jobs"
          description="Confirm the API is running on port 8000 and KOKORO_API_KEY is set in frontend/.env.local."
        />
      ) : !jobs.length ? (
        <EmptyState
          icon={Library}
          title="No jobs yet"
          description="When your script exceeds 5,000 characters in Studio, use Queue job to create a long-form synthesis job."
        />
      ) : (
        <ul className="flex flex-col gap-3">
          {jobs.map((job) => (
            <JobRow
              key={job.id}
              job={job}
              onDelete={() => {
                del.mutate(job.id, {
                  onSuccess: () => toast.success('Job deleted'),
                  onError: (e) => toast.error(userMessage(e)),
                })
              }}
            />
          ))}
        </ul>
      )}
      {data?.next_cursor ? (
        <Button
          type="button"
          variant="secondary"
          disabled={loadingMore}
          className="self-center"
          onClick={() => {
            setLoadingMore(true)
            void api
              .listJobs({ status: st, limit: 20, cursor: cursor ?? data?.next_cursor ?? undefined })
              .then((page) => {
                setExtra((prev) => [...prev, ...page.jobs])
                setCursor(page.next_cursor)
              })
              .finally(() => setLoadingMore(false))
          }}
        >
          {loadingMore ? 'Loading…' : 'Load more'}
        </Button>
      ) : null}
    </div>
  )
}