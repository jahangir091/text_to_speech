import { Download, Play, Trash2 } from 'lucide-react'
import { useRef, useState } from 'react'
import * as api from '@/api/client'
import { toast } from 'sonner'
import { jobAudioUrl } from '@/api/client'
import { userMessage } from '@/api/errors'
import { useDeleteJob, useJobs } from '@/api/queries'
import type { JobOut, JobStatus } from '@/api/types'
import { usePlayerStore } from '@/audio/playerStore'
import { EmptyState } from '@/components/EmptyState'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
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
    <li className="rounded-lg border p-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0 flex-1 space-y-2">
          <p className="line-clamp-2 text-sm">{job.text_preview}</p>
          <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
            <Badge variant={statusVariant(job.status)}>{job.status}</Badge>
            <Badge variant="outline">{job.voice}</Badge>
            <span className="tabular-nums">{job.speed}×</span>
            <span>{new Date(job.created_at).toLocaleString()}</span>
          </div>
          {job.status === 'running' || job.status === 'queued' ? (
            <Progress value={job.progress * 100} aria-label="Job progress" />
          ) : null}
          {job.error ? <p className="text-xs text-destructive">{job.error}</p> : null}
          {job.format === 'pcm' && job.status === 'succeeded' ? (
            <p className="text-xs text-muted-foreground">PCM — download only (browsers cannot play raw PCM).</p>
          ) : null}
        </div>
        <div className="flex shrink-0 gap-1">
          <Button type="button" size="icon" variant="outline" disabled={!canPlay} aria-label="Play" onClick={() => void play()}>
            <Play className="h-4 w-4" />
          </Button>
          <Button
            type="button"
            size="icon"
            variant="outline"
            disabled={job.status !== 'succeeded'}
            aria-label="Download"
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
            <DialogContent>
              <p className="text-sm">Delete this job and its audio?</p>
              <Button variant="destructive" onClick={onDelete}>
                Delete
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
    <div className="flex flex-col gap-4">
      <h1 className="text-lg font-semibold">Library</h1>
      <p className="text-sm text-muted-foreground">
        Long-form jobs are removed automatically after 24 hours (server default).
      </p>
      <div className="max-w-xs space-y-1">
        <Label>Status</Label>
        <Select value={status} onValueChange={(v) => setStatus(v as JobStatus | 'all')}>
          <SelectTrigger />
          <SelectContent>
            <SelectItem value="all">All</SelectItem>
            <SelectItem value="queued">Queued</SelectItem>
            <SelectItem value="running">Running</SelectItem>
            <SelectItem value="succeeded">Succeeded</SelectItem>
            <SelectItem value="failed">Failed</SelectItem>
          </SelectContent>
        </Select>
      </div>
      {isLoading ? (
        <p className="text-sm text-muted-foreground">Loading jobs…</p>
      ) : isError ? (
        <EmptyState title="Could not load jobs" description="Check that the API is running and your proxy key is set." />
      ) : !jobs.length ? (
        <EmptyState title="No jobs yet" description="Create a long-form job from Studio when your script exceeds 5,000 characters." />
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
          variant="outline"
          disabled={loadingMore}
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
          Load more
        </Button>
      ) : null}
    </div>
  )
}