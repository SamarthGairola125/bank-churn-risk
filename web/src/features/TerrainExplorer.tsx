import { Suspense, lazy, useMemo, useState } from 'react'
import type { Terrain } from '../lib/data'
import { pct, useData } from '../lib/data'
import { riskColor } from '../content/project.config'
import { Badge, ErrorBox, Loading, Prov, SceneBoundary, useSettings } from '../components/ui'
import { useEverTrue, useInView } from '../lib/useInView'
import { useScenario } from '../lib/store'
import CopyLink from '../components/CopyLink'
const TerrainScene = lazy(() => import('../three/TerrainScene'))

function Heat2D({ t, z, thr }: { t: Terrain; z: number[]; thr: number }) {
  const nx = t.age.length, nz = t.balance.length, cw = 16, ch = 16, L = 60, T = 10
  return <svg viewBox={`0 0 ${L + nx * cw + 10} ${T + nz * ch + 40}`} width="100%" height="100%" role="img" aria-label="2D risk map by age and balance">
    <title>2D risk map: age (across) by balance (up)</title>
    {t.balance.map((b, bi) => t.age.map((a, ai) => {
      const p = z[bi * nx + ai]
      return <rect key={`${bi}-${ai}`} x={L + ai * cw} y={T + (nz - 1 - bi) * ch} width={cw - 1} height={ch - 1} fill={riskColor(p)}
        stroke={p >= thr ? '#fff' : 'none'} strokeWidth={p >= thr ? 0.6 : 0}><title>{`age ${a}, balance €${b.toLocaleString('en-GB')}: ${(p * 100).toFixed(1)}%`}</title></rect>
    }))}
    {[0, 9, 18, 27, nx - 1].map((ai) => <text key={ai} x={L + ai * cw + cw / 2} y={T + nz * ch + 14} fontSize="10" fill="#CBD5E0" textAnchor="middle">{t.age[ai]}</text>)}
    {[0, 10, 20, nz - 1].map((bi) => <text key={bi} x={L - 6} y={T + (nz - 1 - bi) * ch + 11} fontSize="10" fill="#CBD5E0" textAnchor="end">€{t.balance[bi] / 1000}k</text>)}
    <text x={L + (nx * cw) / 2} y={T + nz * ch + 32} fontSize="11" fill="#A0AEC0" textAnchor="middle">age → (white outline = at or above the threshold)</text>
  </svg>
}

export default function TerrainExplorer() {
  const { motion, mode2d } = useSettings()
  const near = useInView<HTMLElement>('900px')
  const { data, error } = useData<Terrain>('terrain', near.seen)
  const { s, set } = useScenario()
  const geo = s.tg, gender = s.tgen, active = s.ta, products = s.tp, thr = s.thr
  const setGeo = (v: string) => set({ tg: v }), setGender = (v: string) => set({ tgen: v })
  const setActive = (v: number) => set({ ta: v }), setProducts = (v: number) => set({ tp: v })
  const setThr = (v: number | null) => set({ thr: v })
  const [reset, setReset] = useState(0)
  const view = useInView<HTMLDivElement>()
  const want3d = useEverTrue(view.seen && !mode2d)
  const grid = useMemo(() => data?.grids.find((g) => g.geo === geo && g.gender === gender && g.active === active && g.products === products), [data, geo, gender, active, products])
  const threshold = thr ?? data?.threshold ?? 0.3
  const above = grid ? grid.z.filter((v) => v >= threshold).length / grid.z.length : 0
  const seg = (vals: (string | number)[], cur: any, set: (v: any) => void, fmt = (v: any) => String(v)) =>
    <div className="seg">{vals.map((v) => <button key={v} aria-pressed={cur === v} onClick={() => set(v)}>{fmt(v)}</button>)}</div>
  return (
    <section className="block dark" id="terrain" ref={near.ref} style={{ paddingTop: 20 }}>
      <div className="wrap">
        <div className="kicker">3D scene · Risk Terrain</div>
        <h2 className="title">The landscape of risk: age × balance</h2>
        <p className="sub">Height and colour show the model's predicted churn for a customer profile you choose, at every combination of age and balance. The translucent amber plane is the churn-flag threshold: peaks above it get flagged. Hover the surface for exact values.</p>
        {error && <ErrorBox msg={error} />}
        {!data && !error && <Loading what="risk surface" />}
        {data && grid && <div className="stage3d" ref={view.ref}>
          {mode2d ? <div style={{ position: 'absolute', inset: '20px 330px 20px 20px' }}><Heat2D t={data} z={grid.z} thr={threshold} /></div> : null}
          {want3d && <div style={{ position: 'absolute', inset: 0, display: mode2d ? 'none' : 'block' }}><SceneBoundary label="terrain"><Suspense fallback={<div className="fallback">Loading 3D scene…</div>}>
              <TerrainScene z={grid.z} ages={data.age} balances={data.balance} threshold={threshold} motion={motion} resetKey={reset}
                frameloop={view.inView && !mode2d ? 'always' : 'never'} />
            </Suspense></SceneBoundary></div>}
          <div className="hud tr" style={{ width: 300 }}>
            <label>Country</label>{seg(['France', 'Germany', 'Spain'], geo, setGeo)}
            <label>Gender</label>{seg(['Female', 'Male'], gender, setGender)}
            <label>Active member</label>{seg([0, 1], active, setActive, (v) => (v ? 'Active' : 'Inactive'))}
            <label>Number of products</label>{seg([1, 2, 3], products, setProducts)}
            <label htmlFor="thr">Explore the threshold: {pct(threshold, 1)}</label>
            <input id="thr" type="range" min={0.05} max={0.9} step={0.005} value={threshold} onChange={(e) => setThr(Number(e.target.value))} />
            <div style={{ fontSize: 11.5, color: '#A0AEC0' }}>Analysis only: the deployed default stays {pct(data.threshold, 1)}{thr !== null && <> · <a href="#terrain" onClick={(e) => { e.preventDefault(); setThr(null) }}>reset</a></>}</div>
            <div style={{ marginTop: 10, fontSize: 13 }}><b>{pct(above)}</b> of this landscape is at or above the threshold</div>
            <div className="rampbar" style={{ marginTop: 10 }} /><div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11 }}><span>0%</span><span>35%</span><span>100%</span></div>
            <div style={{ marginTop: 10, display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>{!mode2d && <button className="tgl" onClick={() => setReset((r) => r + 1)}>Reset view</button>}<CopyLink label="Copy link" /><Badge kind="estimated" dark /></div>
          </div>
        </div>}
        {data && <p style={{ fontSize: 12.5, color: '#A0AEC0', marginTop: 10 }}>{data.note} Fixed inputs: credit score {data.fixed_inputs.CreditScore}, tenure {data.fixed_inputs.Tenure} years, salary €{Math.round(data.fixed_inputs.EstimatedSalary).toLocaleString('en-GB')}, has a credit card. Not real customers: a map of how the model responds.
          <br /><Prov>{data.header.partition} · {data.header.model} sha {data.header.model_sha256_16.slice(0, 8)}</Prov></p>}
      </div>
    </section>
  )
}
