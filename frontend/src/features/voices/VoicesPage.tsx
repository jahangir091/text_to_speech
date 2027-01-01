import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router'
import { useLanguages, useVoices } from '@/api/queries'
import { EmptyState } from '@/components/EmptyState'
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
    <div className="flex flex-col gap-4">
      <h1 className="text-lg font-semibold">Voices</h1>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="space-y-1">
          <Label>Search</Label>
          <input
            className="flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Name or id"
            aria-label="Search voices"
          />
        </div>
        <div className="space-y-1">
          <Label>Language</Label>
          <Select value={langFilter} onValueChange={setLangFilter}>
            <SelectTrigger>
              <span>{langFilter === 'all' ? 'All' : languages?.find((l) => l.code === langFilter)?.name}</span>
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All</SelectItem>
              {(languages ?? []).map((l) => (
                <SelectItem key={l.code} value={l.code} disabled={!l.available}>
                  {l.name}
                  {!l.available && l.unavailable_reason ? ` (${l.unavailable_reason})` : ''}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-1">
          <Label>Gender</Label>
          <Select value={gender} onValueChange={setGender}>
            <SelectTrigger />
            <SelectContent>
              <SelectItem value="all">All</SelectItem>
              <SelectItem value="female">Female</SelectItem>
              <SelectItem value="male">Male</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div className="flex items-end gap-2 pb-1">
          <Switch id="vblend" checked={blendMode} onCheckedChange={setBlendMode} />
          <Label htmlFor="vblend">Blend mode</Label>
        </div>
      </div>
      {isLoading ? (
        <p className="text-sm text-muted-foreground">Loading voices…</p>
      ) : filtered.length ? (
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
      ) : (
        <EmptyState title="No voices match" description="Try different filters or clear your search." />
      )}
    </div>
  )
}