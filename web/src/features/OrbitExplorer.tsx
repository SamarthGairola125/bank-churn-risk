import { Suspense, lazy, useState } from 'react'
import { pct } from '../lib/data'
import { palette, riskColor } from '../content/project.config'
import { Badge, Loading, SceneBoundary, useSettings } from '../components/ui'
import { useEverTrue, useInView } from '../lib/useInView'
import { useGalaxySelection } from './GalaxyExplorer'
const OrbitScene = lazy(() => import('../three/OrbitScene'))

function Strip2D({ probs, labels, tied, thr }: { probs: number[]; labels: string[]; tied: boolean[]; thr: number }) {
  const W = 600, L = 150, R = 50, h = 34, x = (v: number) => L + v * (W - L - R)
  return <svg viewBox={`0 0 ${W} ${probs.length * h + 30}`} width="100%" role="img" aria-label="Each model's predicted probability for this customer">
    <title>Six models' predictions for this customer</title>
    <line x1={x(thr)} x2={x(thr)} y1={0} y2={probs.length * h} stroke={palette.amber} strokeDasharray="4 4" />
    <text x={x(thr)} y={probs.length * h + 14} textAnchor="middle" fontSize="11" fill="#E0A100">threshold {pct(thr, 1)}</text>
    {probs.map((p, i) => <g key={i}>
      <text x={L - 10} y={i * h + h / 2 + 4} textAnchor="end" fontSize="12.5" fill={tied[i] ? '#E2E8F0' : '#A0AEC0'}>{labels[i]}</text>
      <line x1={x(0)} x2={x(1)} y1={i * h + h / 2} y2={i * h + h / 2} stroke="#2A3E66" />
      <circle cx={x(p)} cy={i * h + h / 2} r={tied[i] ? 8 : 6} fill={riskColor(p)} stroke="#0F1E3D" />
      <text x={x(p) + 12} y={i * h + h / 2 + 4} fontSize="12" fill="#fff" fontWeight="700">{pct(p)}</text>
    </g>)}
  </svg>
}

export default function OrbitExplorer() {
  const { motion, mode2d } = useSettings()
  const near = useInView<HTMLElement>('900px')
  const { data, selected } = useGalaxySelection(near.seen)
  const [reset, setReset] = useState(0)
  const view = useInView<HTMLDivElement>()
  const want3d = useEverTrue(view.seen && !mode2d)
  if (!data || !selected) return <section className="block dark" id="orbit" ref={near.ref} style={{ minHeight: 600 }} aria-busy="true"><div className="wrap"><Loading what="model comparison" /></div></section>
  const tied = data.models.map((m) => data.tied_models.includes(m))
  const tiedP = selected.m.filter((_, i) => tied[i])
  const spread = Math.max(...tiedP) - Math.min(...tiedP)
  const agree = selected.m.filter((p) => (p >= data.threshold) === (selected.p >= data.threshold)).length
  return (
    <section className="block dark" id="orbit" ref={near.ref} style={{ paddingTop: 10 }}>
      <div className="wrap">
        <div className="kicker">3D scene · Model Ensemble Orbit</div>
        <h2 className="title">Do six different models agree about this customer?</h2>
        <p className="sub">The customer selected in the galaxy sits at the centre; each of the six trained models orbits at the height of its predicted probability. The amber ring is the churn-flag threshold. Larger spheres are the four models that were statistically tied on accuracy. Wide disagreement among them is a signal to send the case to human review.</p>
        <div className="grid2" style={{ gridTemplateColumns: '1.5fr 1fr' }}>
          <div className="stage3d" ref={view.ref} style={{ height: 460 }}>
            {mode2d ? <div style={{ position: 'absolute', inset: 20 }}><Strip2D probs={selected.m} labels={data.model_labels} tied={tied} thr={data.threshold} /></div> : null}
            {want3d && <div style={{ position: 'absolute', inset: 0, display: mode2d ? 'none' : 'block' }}><SceneBoundary label="orbit"><Suspense fallback={<div className="fallback">Loading 3D scene…</div>}>
              <OrbitScene probs={selected.m} labels={data.model_labels} tied={tied} threshold={data.threshold} motion={motion} resetKey={reset}
                frameloop={view.inView && !mode2d ? 'always' : 'never'} />
            </Suspense></SceneBoundary></div>}
            {!mode2d && <div className="hud bl"><button className="tgl" onClick={() => setReset((r) => r + 1)}>Reset view</button></div>}
          </div>
          <div className="card">
            <div className="cap" style={{ marginTop: 0 }}>Customer #{selected.k} · {selected.age} y · {selected.geo} · {selected.products} product{selected.products > 1 ? 's' : ''}</div>
            <div style={{ fontSize: 38, fontWeight: 800, color: riskColor(selected.p) }}>{pct(selected.p)} <span style={{ fontSize: 14, color: '#A0AEC0', fontWeight: 400 }}>chosen model (EBM)</span></div>
            <p style={{ fontSize: 14.5, lineHeight: 1.55 }}><b>{agree} of 6</b> models put this customer on the same side of the threshold. The four tied models span <b>{(spread * 100).toFixed(0)} points</b> ({pct(Math.min(...tiedP))}–{pct(Math.max(...tiedP))}).</p>
            <p className="cap">{spread >= 0.15 ? '⚠ Wide spread: equally good models disagree. Treat this score with caution and prefer human review.' : 'Narrow spread: the score is robust to the choice of model.'}</p>
            <Strip2D probs={selected.m} labels={data.model_labels} tied={tied} thr={data.threshold} />
            <div style={{ marginTop: 6 }}><Badge kind="estimated" dark /></div>
          </div>
        </div>
      </div>
    </section>
  )
}
