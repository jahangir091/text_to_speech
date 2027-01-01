import { Loader2, Sparkles, Settings2 } from 'lucide-react'
import { useCallback, useRef, useState } from 'react'
import { toast } from 'sonner'
import * as api from '@/api/client'
import { userMessage } from '@/api/errors'
import { useCreateJob, useHealthReady, useLanguages, useVoices } from '@/api/queries'
import type { AudioFormat } from '@/api/types'
import { stopPreview } from '@/audio/playerStore'
import { createPcmStreamPlayer, readStreamBody } from '@/audio/pcmStreamPlayer'
import { usePlayerStore } from '@/audio/playerStore'
import { buildWavFromPcm16, base64ToBlob, mimeForFormat } from '@/audio/wav'
import { EmptyState } from '@/components/EmptyState'
import { PageHeader } from '@/components/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger } from '@/components/ui/select'
import { Sheet, SheetContent, SheetTrigger } from '@/components/ui/sheet'
import { Slider } from '@/components/ui/slider'
import { Switch } from '@/components/ui/switch'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Textarea } from '@/components/ui/textarea'
import { FollowAlong } from '@/features/studio/FollowAlong'
import { useDraftStore } from '@/features/studio/draftStore'
import { useTakesStore } from '@/features/studio/takesStore'
import { VoiceList } from '@/features/voices/VoiceList'
import { cn } from '@/lib/utils'

const SPEECH_MAX = 5000

export function StudioPage() {
  const draft = useDraftStore()
  const { data: ready } = useHealthReady()
  const { data: languages } = useLanguages()
  const { data: voiceData } = useVoices()
  const createJob = useCreateJob()
  const takes = useTakesStore((s) => s.takes)
  const addTake = useTakesStore((s) => s.addTake)
  const setTake = usePlayerStore((s) => s.setTake)
  const currentTime = usePlayerStore((s) => s.currentTime)
  const currentTake = usePlayerStore((s) => s.currentTake)
  const seekMain = usePlayerStore((s) => s.seekMain)

  const [generating, setGenerating] = useState(false)
  const [phonemes, setPhonemes] = useState<string | null>(null)
  const abortRef = useRef<AbortController | null>(null)
  const playerRef = useRef<Awaited<ReturnType<typeof createPcmStreamPlayer>> | null>(null)

  const voice = draft.resolvedVoice()
  const primaryVoice = voice.split(',')[0]
  const voiceMeta = voiceData?.voices.find((v) => v.id === primaryVoice)
  const langMeta = languages?.find((l) => l.code === voiceMeta?.language_code)
  const followOk = langMeta?.supports_timestamps ?? false
  const longForm = draft.text.length > SPEECH_MAX
  const limit = longForm ? 100_000 : SPEECH_MAX

  const stopGen = useCallback(() => {
    abortRef.current?.abort()
    abortRef.current = null
    playerRef.current?.clear()
    playerRef.current?.close()
    playerRef.current = null
    setGenerating(false)
  }, [])

  const runGenerate = async () => {
    if (!draft.text.trim()) {
      toast.error('Enter some text first.')
      return
    }
    if (draft.text.length > limit) {
      toast.error(`Text exceeds ${limit} characters.`)
      return
    }
    stopPreview()
    stopGen()

    if (longForm) {
      try {
        const key = crypto.randomUUID()
        await createJob.mutateAsync({
          body: { text: draft.text, voice, speed: draft.speed, format: draft.format },
          key,
        })
        toast.success('Long-form job queued. Open Library to track progress.')
      } catch (e) {
        toast.error(userMessage(e))
      }
      return
    }

    const ac = new AbortController()
    abortRef.current = ac
    setGenerating(true)
    setPhonemes(null)

    try {
      const id = crypto.randomUUID()
      let blobUrl = ''
      let duration = 0
      let words = undefined as import('@/api/types').WordTimestamp[] | undefined

      if (draft.followAlong && followOk) {
        const res = await api.speechTimestamps(
          { text: draft.text, voice, speed: draft.speed, format: 'wav' },
          ac.signal,
        )
        duration = res.duration
        words = res.words
        const blob = base64ToBlob(res.audio_base64, mimeForFormat(res.format))
        blobUrl = URL.createObjectURL(blob)
      } else {
        const player = await createPcmStreamPlayer()
        playerRef.current = player
        const res = await api.streamSpeech({ text: draft.text, voice, speed: draft.speed, format: 'pcm' }, ac.signal)
        const chunks = await readStreamBody(res, 'pcm', (c) => player.enqueue(c), ac.signal)
        player.markStreamEnd()
        await new Promise<void>((resolve) => player.onFinished(resolve))
        const wav = buildWavFromPcm16(chunks)
        blobUrl = URL.createObjectURL(wav)
        duration = chunks.reduce((n, c) => n + c.length, 0) / 2 / 24000
      }

      const label = `${voiceMeta?.display_name ?? voice} — "${draft.text.slice(0, 40)}${draft.text.length > 40 ? '…' : ''}"`
      addTake({ id, label, voice, blobUrl, duration, words })
      setTake({ id, label, voice, blobUrl, duration, words })
      toast.success('Speech ready')
    } catch (e) {
      if ((e as Error).name !== 'AbortError') toast.error(userMessage(e))
    } finally {
      playerRef.current?.close()
      playerRef.current = null
      setGenerating(false)
      abortRef.current = null
    }
  }

  const loadPhonemes = async () => {
    try {
      const r = await api.phonemes({ text: draft.text, voice, speed: draft.speed })
      setPhonemes(r.chunks.map((c) => `${c.graphemes}\n${c.phonemes}`).join('\n\n'))
    } catch (e) {
      toast.error(userMessage(e))
    }
  }

  const downloadFormat = async (fmt: AudioFormat) => {
    if (!draft.text.trim()) return
    if (fmt === 'wav' && currentTake?.blobUrl) {
      const a = document.createElement('a')
      a.href = currentTake.blobUrl
      a.download = 'speech.wav'
      a.click()
      return
    }
    toast.message(`Preparing ${fmt.toUpperCase()}…`)
    try {
      const blob = await api.createSpeech({ text: draft.text, voice, speed: draft.speed, format: fmt })
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = `speech.${fmt === 'opus' ? 'ogg' : fmt === 'pcm' ? 'raw' : fmt}`
      a.click()
    } catch (e) {
      toast.error(userMessage(e))
    }
  }

  const settingsPanel = (
    <div className="flex flex-col gap-5">
      <div className="space-y-2">
        <Label className="text-foreground">Voice</Label>
        <div className="max-h-[min(280px,40vh)] overflow-y-auto rounded-lg border border-border pr-1">
          <VoiceList
            voices={voiceData?.voices.filter((v) => v.language_code === voiceMeta?.language_code) ?? voiceData?.voices ?? []}
            selected={voice}
            blendMode={draft.blendMode}
            blendSelected={draft.blendVoices}
            onSelect={(v) => draft.setVoice(v.id)}
            onBlendToggle={(v) => draft.toggleBlendVoice(v.id, v.language_code)}
          />
        </div>
        <div className="flex items-center justify-between gap-2 rounded-lg bg-muted/50 px-3 py-2">
          <Label htmlFor="blend" className="font-normal">
            Blend up to 4 voices
          </Label>
          <Switch id="blend" checked={draft.blendMode} onCheckedChange={draft.setBlendMode} />
        </div>
      </div>
      <div className="space-y-3">
        <div className="flex justify-between text-sm">
          <Label>Speed</Label>
          <span className="tabular-nums font-medium text-foreground">{draft.speed.toFixed(2)}×</span>
        </div>
        <Slider min={0.25} max={4} step={0.05} value={[draft.speed]} onValueChange={([v]) => draft.setSpeed(v)} />
        <div className="flex justify-between text-xs text-muted-foreground">
          <span>Slower</span>
          <span>Faster</span>
        </div>
      </div>
      <div className="space-y-2">
        <Label>Export format</Label>
        <Select value={draft.format} onValueChange={(v) => draft.setFormat(v as AudioFormat)}>
          <SelectTrigger aria-label="Export format">
            <span className="capitalize">{draft.format}</span>
          </SelectTrigger>
          <SelectContent>
            {(['mp3', 'wav', 'flac', 'opus', 'pcm'] as AudioFormat[]).map((f) => (
              <SelectItem key={f} value={f}>
                {f.toUpperCase()}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="flex items-center justify-between gap-3 rounded-xl border border-border bg-muted/30 px-4 py-3">
        <div className="space-y-0.5">
          <Label htmlFor="follow">Follow along</Label>
          <p className="text-xs text-muted-foreground">Word highlight · English only</p>
        </div>
        <Switch
          id="follow"
          checked={draft.followAlong}
          disabled={!followOk}
          onCheckedChange={draft.setFollowAlong}
        />
      </div>
      {takes.length ? (
        <div className="space-y-2">
          <Label>Recent takes</Label>
          <ul className="flex flex-col gap-1">
            {takes.map((t) => (
              <li key={t.id}>
                <button
                  type="button"
                  className="w-full cursor-pointer truncate rounded-lg px-3 py-2 text-left text-xs transition-colors hover:bg-accent"
                  onClick={() => setTake(t)}
                >
                  {t.label}
                </button>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  )

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Studio"
        description="Write your script, pick a voice, and generate speech with streaming playback."
        actions={
          <Sheet>
            <SheetTrigger asChild>
              <Button variant="outline" size="sm" className="lg:hidden">
                <Settings2 className="h-4 w-4" aria-hidden />
                Settings
              </Button>
            </SheetTrigger>
            <SheetContent side="right" className="overflow-y-auto">
              <h2 className="mb-4 text-lg font-semibold">Voice & output</h2>
              {settingsPanel}
            </SheetContent>
          </Sheet>
        }
      />

      <div className="grid flex-1 gap-6 lg:grid-cols-[1fr_340px]">
        <Card className="flex flex-col">
          <CardHeader className="flex-row items-start justify-between space-y-0">
            <div>
              <CardTitle>Script</CardTitle>
              <CardDescription>Paste or type up to {limit.toLocaleString()} characters. Ctrl+Enter to generate.</CardDescription>
            </div>
          </CardHeader>
          <CardContent className="flex flex-1 flex-col gap-4">
            <Textarea
              value={draft.text}
              onChange={(e) => draft.setText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                  e.preventDefault()
                  if (!generating && ready !== false) void runGenerate()
                }
              }}
              className="min-h-[min(320px,50vh)] flex-1"
              aria-label="Speech text"
              placeholder="Start typing or paste your script here…"
              maxLength={limit}
            />
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
              <p
                className={cn(
                  'text-sm tabular-nums',
                  draft.text.length > SPEECH_MAX ? 'font-medium text-amber-700 dark:text-amber-300' : 'text-muted-foreground',
                )}
              >
                {draft.text.length.toLocaleString()} / {limit.toLocaleString()}
                {longForm ? ' · long-form job' : ''}
              </p>
              <div className="flex flex-wrap gap-2">
                {generating ? (
                  <Button type="button" variant="destructive" onClick={stopGen}>
                    Stop
                  </Button>
                ) : (
                  <Button
                    type="button"
                    disabled={ready === false}
                    onClick={() => void runGenerate()}
                    className="min-w-[8.5rem]"
                  >
                    <Sparkles className="h-4 w-4" aria-hidden />
                    {longForm ? 'Queue job' : 'Generate'}
                  </Button>
                )}
                <Button type="button" variant="secondary" disabled={generating} onClick={() => void downloadFormat(draft.format)}>
                  Download
                </Button>
              </div>
            </div>

            {generating ? (
              <p className="flex items-center gap-2 text-sm text-muted-foreground" role="status" aria-live="polite">
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
                Synthesizing audio…
              </p>
            ) : null}

            {currentTake?.words?.length ? (
              <div className="space-y-2">
                <Label>Follow along</Label>
                <FollowAlong words={currentTake.words} currentTime={currentTime} onSeek={seekMain} />
              </div>
            ) : null}

            <Tabs defaultValue="script">
              <TabsList className="w-full justify-start">
                <TabsTrigger value="script">Script</TabsTrigger>
                <TabsTrigger value="phonemes" onClick={() => void loadPhonemes()}>
                  Phonemes
                </TabsTrigger>
              </TabsList>
              <TabsContent value="phonemes" className="mt-3">
                {phonemes ? (
                  <pre className="max-h-48 overflow-auto rounded-xl border border-border bg-muted/40 p-4 font-mono text-xs leading-relaxed">
                    {phonemes}
                  </pre>
                ) : (
                  <EmptyState
                    title="Phoneme preview"
                    description="Open this tab to inspect how Kokoro segments your text."
                  />
                )}
              </TabsContent>
            </Tabs>
          </CardContent>
        </Card>

        <Card className="hidden lg:block lg:sticky lg:top-20 lg:self-start">
          <CardHeader>
            <CardTitle>Voice & output</CardTitle>
            <CardDescription>Preview voices and tune speed before you generate.</CardDescription>
          </CardHeader>
          <CardContent>{settingsPanel}</CardContent>
        </Card>
      </div>
    </div>
  )
}