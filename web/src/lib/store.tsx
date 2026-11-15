import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'

// Single source of truth for the explorable "scenario". It is mirrored into the URL query string
// (?sel=…&color=…) so any view can be shared as a link. Only view settings are stored, never personal data.
export type Layout = 'pca' | 'personas'
export type Scenario = {
  sel: number | null; color: 'risk' | 'persona' | 'actual'; layout: Layout
  tg: string; tgen: string; ta: number; tp: number; thr: number | null
}
const DEFAULT: Scenario = { sel: null, color: 'risk', layout: 'pca', tg: 'Germany', tgen: 'Female', ta: 0, tp: 1, thr: null }

function fromUrl(): Scenario {
  const q = new URLSearchParams(typeof window !== 'undefined' ? window.location.search : '')
  const s = { ...DEFAULT }
  const n = (k: string) => (q.get(k) !== null && !Number.isNaN(Number(q.get(k))) ? Number(q.get(k)) : null)
  if (n('sel') !== null) s.sel = n('sel')
  if (['risk', 'persona', 'actual'].includes(q.get('color') || '')) s.color = q.get('color') as Scenario['color']
  if (['pca', 'personas'].includes(q.get('layout') || '')) s.layout = q.get('layout') as Layout
  if (['France', 'Germany', 'Spain'].includes(q.get('tg') || '')) s.tg = q.get('tg')!
  if (['Female', 'Male'].includes(q.get('tgen') || '')) s.tgen = q.get('tgen')!
  if (n('ta') === 0 || n('ta') === 1) s.ta = n('ta')!
  if ([1, 2, 3].includes(n('tp') ?? -1)) s.tp = n('tp')!
  const t = n('thr'); if (t !== null && t >= 0.05 && t <= 0.9) s.thr = t
  return s
}

export function scenarioUrl(s: Scenario): string {
  const q = new URLSearchParams()
  if (s.sel !== null) q.set('sel', String(s.sel))
  if (s.color !== DEFAULT.color) q.set('color', s.color)
  if (s.layout !== DEFAULT.layout) q.set('layout', s.layout)
  if (s.tg !== DEFAULT.tg) q.set('tg', s.tg)
  if (s.tgen !== DEFAULT.tgen) q.set('tgen', s.tgen)
  if (s.ta !== DEFAULT.ta) q.set('ta', String(s.ta))
  if (s.tp !== DEFAULT.tp) q.set('tp', String(s.tp))
  if (s.thr !== null) q.set('thr', s.thr.toFixed(3))
  const qs = q.toString()
  return `${window.location.origin}${window.location.pathname}${qs ? '?' + qs : ''}${window.location.hash}`
}

type Store = { s: Scenario; set: (patch: Partial<Scenario>) => void; reset: () => void }
const Ctx = createContext<Store>({ s: DEFAULT, set: () => {}, reset: () => {} })
export const useScenario = () => useContext(Ctx)

export function ScenarioProvider({ children }: { children: ReactNode }) {
  const [s, setS] = useState<Scenario>(fromUrl)
  useEffect(() => {
    const t = setTimeout(() => {
      try { window.history.replaceState(null, '', scenarioUrl(s)) } catch { /* sandboxed viewers may refuse */ }
    }, 250)
    return () => clearTimeout(t)
  }, [s])
  const value = useMemo(() => ({ s, set: (p: Partial<Scenario>) => setS((o) => ({ ...o, ...p })), reset: () => setS(DEFAULT) }), [s])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

// Copy text from a click handler; falls back to a prompt-free selection box when the clipboard is blocked.
export async function copyText(text: string): Promise<boolean> {
  try { await navigator.clipboard.writeText(text); return true } catch { return false }
}
