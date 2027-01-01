import { Search } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router'
import { useLanguages, useVoices } from '@/api/queries'
import { EmptyState } from '@/components/EmptyState'
import { PageHeader } from '@/components/PageHeader'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger } from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import { useDraftStore } from '@/features/studio/draftStore'
import { VoiceList } from '@/features/voices/VoiceList'

export function VoicesPage() {
  const { data: voices, isLoading } = useVoices()
  const { data: languages } = useLanguages()
  const navigate = useNavigate()
  const setVoice = useDraftStore((s) => s.setVoice)
  const setBlendMode = useDraftStore((s) => s.setBlendMode)
  const blendMode = useDraftStore((s) => s.blendMode)
  const blendVoices = useDraftStore((s) => s.blendVoices)
  const toggleBlend = useDraftStore((s) => s.toggleBlendVoice)

  const [langFilter, setLangFilter] = useState<string>('all')
  const [gender, setGender] = useState<string>('all')
  const [search, setSearch] = useState('')

  const filtered = useMemo(() => {
    let list = voices?.voices ?? []
    if (langFilter !== 'all') list = list.filter((v) => v.language_code === langFilter)
    if (gender !== 'all') list = list.filter((v) => v.gender === gender)
    if (search.trim()) {
      const q = search.toLowerCase()
      list = list.filter((v) => v.display_name.toLowerCase().includes(q) || v.id.includes(q))
    }
    return list
  }, [voices, langFilter, gender, search])

  const useVoice = (id: string) => {
    setVoice(id)
    void navigate('/')
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Voices"
        description="Browse 54 Kokoro voices, star favourites, and preview before you commit in Studio."
      />

      <Card>
        <CardContent className="grid gap-4 pt-6 sm:grid-cols-2 lg:grid-cols-4">
          <div className="space-y-2 sm:col-span-2">
            <Label htmlFor="voice-search">Search</Label>
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
              <Input
                id="voice-search"
                className="pl-9"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Name or voice id"
              />
            </div>
          </div>
          <div className="space-y-2">
            <Label>Language</Label>
            <Select value={langFilter} onValueChange={setLangFilter}>
              <SelectTrigger aria-label="Filter by language">
                <span>{langFilter === 'all' ? 'All languages' : languages?.find((l) => l.code === langFilter)?.name}</span>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All languages</SelectItem>
                {(languages ?? []).map((l) => (
                  <SelectItem key={l.code} value={l.code} disabled={!l.available}>
                    {l.name}
                    {!l.available && l.unavailable_reason ? ` — ${l.unavailable_reason}` : ''}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-2">
            <Label>Gender</Label>
            <Select value={gender} onValueChange={setGender}>
              <SelectTrigger aria-label="Filter by gender">
                <span className="capitalize">{gender === 'all' ? 'All genders' : gender}</span>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All</SelectItem>
                <SelectItem value="female">Female</SelectItem>
                <SelectItem value="male">Male</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="flex items-center justify-between gap-2 rounded-lg border border-border px-4 py-3 sm:col-span-2 lg:col-span-4">
            <div>
              <Label htmlFor="vblend">Blend mode</Label>
              <p className="text-xs text-muted-foreground">Combine up to 4 voices of the same language</p>
            </div>
            <Switch id="vblend" checked={blendMode} onCheckedChange={setBlendMode} />
          </div>
        </CardContent>
      </Card>

      {isLoading ? (
        <p className="text-sm text-muted-foreground">Loading voices…</p>
      ) : filtered.length ? (
        <Card>
          <CardContent className="pt-6">
            <VoiceList
              voices={filtered}
              blendMode={blendMode}
              blendSelected={blendVoices}
              onBlendToggle={(v) => toggleBlend(v.id, v.language_code)}
              showUseButton
              onUse={(v) => {
                if (!blendMode) useVoice(v.id)
                else useVoice(useDraftStore.getState().resolvedVoice())
              }}
            />
          </CardContent>
        </Card>
      ) : (
        <EmptyState title="No voices match" description="Try clearing filters or searching with a different term." />
      )}
    </div>
  )
}