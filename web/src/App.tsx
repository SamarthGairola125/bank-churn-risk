import { useCallback, useEffect, useMemo, useState } from 'react'
import type { Summary } from './lib/data'
import { prefersReducedMotion, useData, webglAvailable } from './lib/data'
import { project } from './content/project.config'
import { Badge, ErrorBox, Loading, Prov, Settings } from './components/ui'
import Palette, { type Cmd } from './components/Palette'
import { ScenarioProvider, copyText, scenarioUrl, useScenario } from './lib/store'
import Hero from './features/Hero'
import Story from './features/Story'
import GalaxyExplorer from './features/GalaxyExplorer'
import OrbitExplorer from './features/OrbitExplorer'
import TerrainExplorer from './features/TerrainExplorer'
import Scorer from './features/Scorer'
import Trust from './features/Trust'

const SECTIONS = [['story', 'Story'], ['galaxy', 'Galaxy'], ['orbit', 'Orbit'], ['terrain', 'Terrain'], ['score', 'Score'], ['trust', 'Trust']]
const SLIDES = ['top', ...SECTIONS.map(([id]) => id)]
type Theme = 'light' | 'dark'

const store = {
  get(k: string) { try { return window.localStorage.getItem(k) } catch { return null } },
  set(k: string, v: string) { try { window.localStorage.setItem(k, v) } catch { /* storage blocked: keep in memory */ } },
}
function initialTheme(): Theme {
  const saved = store.get('ecb-theme'); if (saved === 'light' || saved === 'dark') return saved
  try { return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light' } catch { return 'light' }
}

export default function App() { return <ScenarioProvider><Shell /></ScenarioProvider> }

function Shell() {
  const { data: s, error } = useData<Summary>('summary')
  const { s: scen, set, reset } = useScenario()
  const hasGL = webglAvailable()
  const [motion, setMotion] = useState(!prefersReducedMotion())
  const [mode2d, setMode2d] = useState(!hasGL)
  const [theme, setTheme] = useState<Theme>(initialTheme)
  const [active, setActive] = useState('')
  const [pal, setPal] = useState(false)
  const [slide, setSlide] = useState<number | null>(null)
  const [toast, setToast] = useState('')

  useEffect(() => { document.documentElement.dataset.theme = theme; store.set('ecb-theme', theme) }, [theme])
  useEffect(() => {
    const onScroll = () => {
      let cur = ''
      for (const [id] of SECTIONS) { const el = document.getElementById(id); if (el && el.getBoundingClientRect().top < 120) cur = id }
      setActive(cur)
    }
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  // presentation mode: one section per "slide"; arrows/space/PageUp/PageDown move, Esc exits
  useEffect(() => {
    const root = document.documentElement
    root.classList.toggle('present', slide !== null)
    SLIDES.forEach((id, i) => document.getElementById(id)?.classList.toggle('on-slide', slide === i))
    if (slide !== null) window.scrollTo({ top: 0 })
  }, [slide, s])
  const say = (t: string) => { setToast(t); setTimeout(() => setToast(''), 2200) }
  const go = (id: string) => { setSlide(null); setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: motion ? 'smooth' : 'auto' }), 0) }
  const copyLink = useCallback(async () => { say((await copyText(scenarioUrl(scen))) ? 'Link to this view copied' : 'Copy blocked — use the address bar') }, [scen])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const typing = (e.target as HTMLElement)?.closest?.('input, select, textarea')
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); setPal((p) => !p); return }
      if (pal || typing) return
      if (slide !== null) {
        if (['ArrowRight', 'PageDown', ' '].includes(e.key)) { e.preventDefault(); setSlide((x) => Math.min(SLIDES.length - 1, (x ?? 0) + 1)) }
        else if (['ArrowLeft', 'PageUp'].includes(e.key)) { e.preventDefault(); setSlide((x) => Math.max(0, (x ?? 0) - 1)) }
        else if (e.key === 'Escape') setSlide(null)
      } else if (e.key === 'p' && !e.ctrlKey && !e.metaKey && !e.altKey) setSlide(0)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [pal, slide])

  const commands: Cmd[] = useMemo(() => [
    ...SLIDES.map((id) => ({ id: 'go-' + id, label: `Go to ${id === 'top' ? 'Overview' : SECTIONS.find(([k]) => k === id)![1]}`, hint: 'section', run: () => go(id) })),
    { id: 'present', label: 'Start presentation mode', hint: 'P · ←/→ · Esc', run: () => setSlide(0) },
    { id: 'theme', label: `Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`, hint: 'appearance', run: () => setTheme((t) => (t === 'dark' ? 'light' : 'dark')) },
    { id: 'motion', label: `Turn motion ${motion ? 'off' : 'on'}`, hint: 'accessibility', run: () => setMotion((m) => !m) },
    ...(hasGL ? [{ id: '2d', label: mode2d ? 'Show 3D scenes' : 'Switch to 2D views', hint: 'accessibility', run: () => setMode2d((m) => !m) }] : []),
    { id: 'layout', label: `Galaxy: arrange by ${scen.layout === 'pca' ? 'persona' : 'profile (PCA)'}`, hint: 'galaxy', run: () => { set({ layout: scen.layout === 'pca' ? 'personas' : 'pca' }); go('galaxy') } },
    { id: 'c-risk', label: 'Galaxy: colour by predicted risk', hint: 'galaxy', run: () => set({ color: 'risk' }) },
    { id: 'c-persona', label: 'Galaxy: colour by persona', hint: 'galaxy', run: () => set({ color: 'persona' }) },
    { id: 'c-actual', label: 'Galaxy: colour by actual outcome', hint: 'galaxy', run: () => set({ color: 'actual' }) },
    { id: 'copy', label: 'Copy link to this view', hint: 'share', run: copyLink },
    { id: 'reset', label: 'Reset all explorer settings', hint: 'share', run: () => { reset(); say('Explorer settings reset') } },
  ], [theme, motion, mode2d, hasGL, scen, set, reset, copyLink]) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <Settings.Provider value={{ motion, mode2d }}>
      <a className="skip" href="#story">Skip to content</a>
      <nav className="nav" aria-label="Main">
        <div className="wrap">
          <a className="brand" href="#top" style={{ textDecoration: 'none' }}><i />{project.name}</a>
          <div className="links">{SECTIONS.map(([id, l]) => <a key={id} href={`#${id}`} className={active === id ? 'on' : ''} aria-current={active === id ? 'true' : undefined}>{l}</a>)}</div>
          <div className="toggles">
            <button className="tgl" onClick={() => setPal(true)} title="Command palette (Ctrl/⌘ K)" aria-label="⌘K command palette">⌘K</button>
            <button className="tgl" onClick={() => setSlide(0)} title="Presentation mode (P)">Present</button>
            <button className="tgl" aria-pressed={theme === 'dark'} onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))} title="Dark or light theme">{theme === 'dark' ? '☾ Dark' : '☀ Light'}</button>
            <button className="tgl" aria-pressed={motion} onClick={() => setMotion((m) => !m)} title="Turn auto-rotation and animations on or off">Motion {motion ? 'on' : 'off'}</button>
            <button className="tgl" aria-pressed={mode2d} disabled={!hasGL} onClick={() => setMode2d((m) => !m)} title={hasGL ? 'Switch 3D scenes to exact 2D views' : '3D is unavailable on this device; showing 2D'}>2D mode</button>
          </div>
        </div>
      </nav>
      {!hasGL && <div className="err" style={{ borderRadius: 0 }} role="status">WebGL isn't available in this browser, so 3D scenes are shown as 2D views. Everything else works normally.</div>}
      {error && <div className="wrap" style={{ padding: 40 }}><ErrorBox msg={error} /></div>}
      {!s && !error && <div style={{ minHeight: '100vh' }}><Loading what="results" /></div>}
      {s && <main>
        <Hero summary={s} />
        <Story s={s} />
        <GalaxyExplorer />
        <OrbitExplorer />
        <TerrainExplorer />
        <Scorer />
        <Trust s={s} />
      </main>}
      <footer>
        <div className="wrap grid3">
          <div><h4>{project.name}</h4><p>{project.status}</p><p>{project.repoNote}</p><p>Shortcuts: <kbd>Ctrl/⌘ K</kbd> commands · <kbd>P</kbd> present</p></div>
          <div><h4>How to read the badges</h4><p><Badge kind="observed" dark /> measured in the data<br /><Badge kind="estimated" dark /> produced by the model<br /><Badge kind="assumed" dark /> an input you set<br /><Badge kind="simulated" dark /> a synthetic scenario</p></div>
          <div><h4>Provenance</h4>{s && <p><Prov>{s.header.model} · model sha {s.header.model_sha256_16}</Prov><br /><Prov>split sha {s.header.split_sha256_16}</Prov><br /><Prov>data built {s.header.generated_at.slice(0, 10)}</Prov></p>}
            <p>Reproduce: <code>python -m scripts.build_web_artifacts</code> then <code>npm run build</code> in <code>web/</code>.</p></div>
        </div>
      </footer>
      <Palette open={pal} onClose={() => setPal(false)} commands={commands} />
      {slide !== null && <div className="present-bar" role="toolbar" aria-label="Presentation controls">
        <button onClick={() => setSlide((x) => Math.max(0, (x ?? 0) - 1))} aria-label="Previous slide">←</button>
        <span aria-live="polite">{slide + 1} / {SLIDES.length}</span>
        <button onClick={() => setSlide((x) => Math.min(SLIDES.length - 1, (x ?? 0) + 1))} aria-label="Next slide">→</button>
        <button onClick={() => setSlide(null)}>Exit (Esc)</button>
      </div>}
      <div role="status" aria-live="polite" className={toast ? 'present-bar' : 'sr-only'} style={toast ? { bottom: 70 } : undefined}>{toast}</div>
    </Settings.Provider>
  )
}
