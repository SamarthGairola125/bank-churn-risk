import { Suspense, lazy, useMemo, useState } from 'react'
import type { Galaxy, Point } from '../lib/data'
import { pct, eur, useData } from '../lib/data'
import { palette, riskColor } from '../content/project.config'
import { Badge, ErrorBox, IconArray, Loading, Prov, SceneBoundary, useSettings } from '../components/ui'
import CopyLink from '../components/CopyLink'
import { colorOf, type ColorBy } from '../three/colors'
import { useEverTrue, useInView } from '../lib/useInView'
import { useScenario } from '../lib/store'
const GalaxyScene = lazy(() => import('../three/GalaxyScene'))

function Scatter2D({ points, colorBy, personaIndex, onSelect, selected, layout }: { points: Point[]; colorBy: ColorBy; personaIndex: Record<string, number>; onSelect: (p: Point) => void; selected: Point | null; layout: string }) {
  if (layout === 'personas') {
    // 2D twin of the constellations: one row of dots per persona, ordered by risk
    const groups = Array.from(new Set(points.map((p) => p.persona))).sort()
    return <div style={{ overflowY: 'auto', height: '100%', paddingRight: 8 }}>{groups.map((g) => {
      const m = points.filter((p) => p.persona === g).sort((a, b) => b.p - a.p)
      return <div key={g} style={{ marginBottom: 14 }}><div style={{ fontSize: 12.5, color: '#E2E8F0' }}><b>{g}</b> · n={m.length} · observed churn {pct(m.reduce((a, p) => a + p.exited, 0) / m.length)}</div>
        <svg viewBox={`0 0 600 ${Math.ceil(m.length / 100) * 6 + 4}`} width="100%" role="img" aria-label={`${g}: ${m.length} customers`}>
          {m.map((p, i) => <circle key={p.k} cx={(i % 100) * 6 + 3} cy={Math.floor(i / 100) * 6 + 3} r={2.4} fill={colorOf(p, colorBy, personaIndex)} onClick={() => onSelect(p)} style={{ cursor: 'pointer' }}
            stroke={selected?.k === p.k ? palette.amber : 'none'} strokeWidth={2} />)}</svg></div>
    })}</div>
  }
  const S = 600, m = 20, x = (v: number) => m + ((v + 10) / 20) * (S - 2 * m), y = (v: number) => S - m - ((v + 10) / 20) * (S - 2 * m)
  return <svg viewBox={`0 0 ${S} ${S}`} width="100%" height="100%" role="img" aria-label="2D view: principal components 1 and 2">
    <title>2D view of the galaxy (PC1 × PC2)</title>
    {points.map((p) => <circle key={p.k} cx={x(p.x)} cy={y(p.y)} r={2.6} fill={colorOf(p, colorBy, personaIndex)} opacity={0.85}
      onClick={() => onSelect(p)} style={{ cursor: 'pointer' }} />)}
    {selected && <circle cx={x(selected.x)} cy={y(selected.y)} r={8} fill="none" stroke={palette.amber} strokeWidth={2.5} />}
    <text x={S - m} y={S - 6} textAnchor="end" fontSize="11" fill="#A0AEC0">PC1 →</text><text x={8} y={m} fontSize="11" fill="#A0AEC0">↑ PC2</text>
  </svg>
}

export function CustomerCard({ p, threshold }: { p: Point; threshold: number }) {
  const max = Math.max(...p.drivers.map((d) => Math.abs(d.v)))
  return <div className="cust fade" key={p.k}>
    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'flex-start' }}>
      <div><div style={{ fontSize: 12, color: '#A0AEC0' }}>Held-out customer #{p.k} · {p.part} batch</div>
        <div className="big num" style={{ color: riskColor(p.p) }}>{pct(p.p)}</div>
        <div style={{ fontSize: 13 }}>{p.tier} risk · churn flag <b>{p.p >= threshold ? 'YES' : 'NO'}</b></div>
        <div style={{ marginTop: 4 }}><Badge kind="estimated" dark /></div></div>
      <IconArray p={p.p} size={9} rest="#2F4470" />
    </div>
    <div style={{ fontSize: 12.5, color: '#CBD5E0', margin: '8px 0' }}>{p.age} y · {p.gender} · {p.geo} · {p.products} product{p.products > 1 ? 's' : ''} · {p.active ? 'active' : 'inactive'} · {eur(p.balance)} · {p.tenure} yrs tenure</div>
    <div style={{ fontSize: 12, color: '#A0AEC0', textTransform: 'uppercase', letterSpacing: '.8px' }}>Why the model says so</div>
    {p.drivers.map((d) => <div className="drv" key={d.text}>
      <div style={{ flex: 1 }}>{d.text}<div className="bar" style={{ width: `${Math.max(6, (100 * Math.abs(d.v)) / max)}%`, background: d.v > 0 ? '#E0623F' : '#5FB38A' }} /></div>
      <span style={{ fontSize: 11.5, color: d.v > 0 ? '#F6AD8F' : '#9AE6B4', whiteSpace: 'nowrap' }}>{d.v > 0 ? '▲ raises' : '▼ lowers'}</span></div>)}
    <div style={{ marginTop: 8, fontSize: 12.5 }}>Persona: <b>{p.persona}</b></div>
    <div style={{ marginTop: 6, fontSize: 12.5 }}>What actually happened: <b>{p.exited ? 'left the bank' : 'stayed'}</b> <Badge kind="observed" dark /></div>
    <div style={{ marginTop: 8 }}><a href="#orbit" style={{ color: '#E0A100', fontSize: 12.5 }}>See how all six models scored this customer ↓</a></div>
  </div>
}

export function useGalaxySelection(enabled = true) {
  const { data } = useData<Galaxy>('galaxy', enabled)
  const { s, set } = useScenario()
  const fallback = data ? (data.points.find((p) => p.p > 0.6 && p.part === 'test') || data.points[0]) : null
  const selected = data ? (s.sel !== null ? data.points.find((p) => p.k === s.sel) || fallback : fallback) : null
  return { data, selected, select: (p: Point) => set({ sel: p.k }) }
}

export default function GalaxyExplorer() {
  const { motion, mode2d } = useSettings()
  const near = useInView<HTMLElement>('900px')
  const { error } = useData<Galaxy>('galaxy', near.seen)
  const { data, selected, select } = useGalaxySelection(near.seen)
  const { s, set } = useScenario()
  const [tiers, setTiers] = useState<string[]>(['Low', 'Medium', 'High', 'Very high'])
  const [reset, setReset] = useState(0)
  const view = useInView<HTMLDivElement>()
  const want3d = useEverTrue(view.seen && !mode2d)
  
  const personaIndex = useMemo(() => {
    const names = Array.from(new Set((data?.points || []).map((p) => p.persona).filter((n) => n !== 'Below risk threshold'))).sort()
    return Object.fromEntries(names.map((n, i) => [n, i])) as Record<string, number>
  }, [data])
  const pts = useMemo(() => (data?.points || []).filter((p) => tiers.includes(p.tier)), [data, tiers])
  const toggleTier = (t: string) => setTiers((x) => (x.includes(t) ? (x.length > 1 ? x.filter((y) => y !== t) : x) : [...x, t]))
  return (
    <section className="block dark" id="galaxy" ref={near.ref}>
      <div className="wrap">
        <div className="kicker">3D scenes · Record Galaxy & Archetype Constellations</div>
        <h2 className="title">4,000 real customers the model never trained on</h2>
        <p className="sub">Each point is one held-out customer. In the <b>profile layout</b> similar customers sit close together; switch to <b>personas</b> and the galaxy regroups into the four high-risk archetypes found by clustering. Drag to orbit, scroll to zoom, click a point to see why the model scored it.</p>
        {error && <ErrorBox msg={error} />}
        {!data && !error && <Loading what="customers" />}
        {data && <div className="stage3d" ref={view.ref}>
          {mode2d ? <div style={{ position: 'absolute', inset: '60px 360px 20px 320px' }}><Scatter2D points={pts} colorBy={s.color} personaIndex={personaIndex} onSelect={select} selected={selected} layout={s.layout} /></div> : null}
          {want3d && <div style={{ position: 'absolute', inset: 0, display: mode2d ? 'none' : 'block' }}><SceneBoundary label="galaxy"><Suspense fallback={<div className="fallback">Loading 3D scene…</div>}>
            <GalaxyScene points={pts} colorBy={s.color} personaIndex={personaIndex} onSelect={select} selected={selected} layout={s.layout}
              motion={motion} resetKey={reset} frameloop={view.inView && !mode2d ? 'always' : 'never'}
              axisLabels={data.axes.map((a) => `${a.axis} · ${a.top_inputs[0].split(' ')[0]}`)} />
          </Suspense></SceneBoundary></div>}
          <div className="hud tl">
            <label>Layout</label>
            <div className="seg" role="group" aria-label="Layout">
              {([['pca', 'Profile (PCA)'], ['personas', 'Personas']] as const).map(([k, l]) => <button key={k} aria-pressed={s.layout === k} onClick={() => set({ layout: k })}>{l}</button>)}
            </div>
            <label>Colour by</label>
            <div className="seg" role="group" aria-label="Colour points by">
              {([['risk', 'Predicted risk'], ['persona', 'Persona'], ['actual', 'Actual outcome']] as [ColorBy, string][]).map(([k, l]) =>
                <button key={k} aria-pressed={s.color === k} onClick={() => set({ color: k })}>{l}</button>)}
            </div>
            <label>Show risk tiers</label>
            <div className="seg" role="group" aria-label="Filter by risk tier">
              {['Low', 'Medium', 'High', 'Very high'].map((t) => <button key={t} aria-pressed={tiers.includes(t)} onClick={() => toggleTier(t)}>{t}</button>)}
            </div>
            <label>Legend</label>
            {s.color === 'risk' && <><div className="rampbar" /><div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11 }}><span>0%</span><span>35%</span><span>100%</span></div></>}
            {s.color === 'actual' && <div className="legend"><span><i style={{ background: '#C0283E' }} />left</span><span><i style={{ background: '#7FB3D5' }} />stayed</span></div>}
            {s.color === 'persona' && <div className="legend">{Object.entries(personaIndex).map(([n, i]) => <span key={n}><i style={{ background: palette.personas[i % 5] }} />{n}</span>)}<span><i style={{ background: '#4A5A7A' }} />below threshold</span></div>}
            <div style={{ marginTop: 10, display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
              {!mode2d && <button className="tgl" onClick={() => setReset((r) => r + 1)}>Reset view</button>}
              <CopyLink label="Copy link" />
              <span style={{ fontSize: 11.5, color: '#A0AEC0' }}>{pts.length.toLocaleString('en-GB')} shown</span>
            </div>
          </div>
          <div className="hud br" aria-live="polite">{selected && <CustomerCard p={selected} threshold={data.threshold} />}</div>
        </div>}
        {data && <p style={{ fontSize: 12.5, color: '#A0AEC0', marginTop: 10 }}>{data.note} {s.layout === 'personas' && 'Persona clusters were found by k-means on high-risk training customers (stable across random seeds); labels describe cluster averages, not any individual. '}Axes: {data.axes.map((a) => `${a.axis} (${pct(a.explained_variance)} of variance; ${a.top_inputs.join(', ')})`).join(' · ')}
          <br /><Prov>{data.header.partition} · {data.header.model} sha {data.header.model_sha256_16.slice(0, 8)}</Prov></p>}
      </div>
    </section>
  )
}
