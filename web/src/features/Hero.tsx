import { Suspense, lazy, useEffect, useMemo, useState } from 'react'
import type { Galaxy, Summary } from '../lib/data'
import { pct, useData } from '../lib/data'
import { project } from '../content/project.config'
import { Badge, Prov, SceneBoundary, Tween, useSettings } from '../components/ui'
import { useInView } from '../lib/useInView'
const GalaxyScene = lazy(() => import('../three/GalaxyScene'))

export default function Hero({ summary }: { summary: Summary }) {
  const { motion, mode2d } = useSettings()
  const view = useInView<HTMLDivElement>('0px')
  const ci = summary.test.ci
  const personaIndex = useMemo(() => ({}), [])
  // Start the decorative 3D backdrop only once the page is idle (or on first interaction), so the
  // text and numbers paint first and the main thread is free while the page loads.
  const [ready, setReady] = useState(false)
  useEffect(() => {
    let done = false; const go = () => { if (!done) { done = true; setReady(true) } }
    const ric = (window as any).requestIdleCallback as undefined | ((cb: () => void, o?: object) => number)
    const t = window.setTimeout(() => (ric ? ric(go, { timeout: 2000 }) : go()), 2500)
    const evs = ['pointerdown', 'keydown', 'wheel', 'touchstart']
    evs.forEach((e) => window.addEventListener(e, go, { once: true, passive: true }))
    return () => { window.clearTimeout(t); evs.forEach((e) => window.removeEventListener(e, go)) }
  }, [])
  const g = useData<Galaxy>('galaxy', ready && !mode2d)
  return (
    <header className="hero" id="top">
      <div className="stage" ref={view.ref} aria-hidden="true">
        {g.data && view.seen && ready && !mode2d && <div style={{ position: 'absolute', inset: 0, display: mode2d ? 'none' : 'block' }}><SceneBoundary label="hero"><Suspense fallback={null}>
          <GalaxyScene points={g.data.points} colorBy="risk" personaIndex={personaIndex} onSelect={() => {}} selected={null}
            motion={motion} interactive={false} frameloop={view.inView && !mode2d ? 'always' : 'never'} />
        </Suspense></SceneBoundary></div>}
      </div>
      <div className="wrap">
        <div className="copy">
          <div className="eyebrow">Explainable churn intelligence · 10,000 customers</div>
          <h1>{project.name}</h1>
          <p className="lead">{project.tagline} Every dot behind this text is a real held-out customer, coloured by the model's predicted risk.</p>
          <div className="cta">
            <a className="btn primary" href="#story">Explore the findings</a>
            <a className="btn ghost" href="#galaxy">Enter the 3D galaxy</a>
          </div>
        </div>
        <div className="kpis" role="group" aria-label="Headline results on the sealed test set">
          {[
            ['Ranking accuracy (ROC-AUC)', ci.roc_auc, (v: number) => v.toFixed(3), true],
            ['Leavers caught (recall)', ci.recall, (v: number) => pct(v), true],
            ['Flags that are right (precision)', ci.precision, (v: number) => pct(v), true],
          ].map(([t, arr, f]: any) => <div className="kpi" key={t}>
            <div className="v"><Tween value={arr[0]} format={f} /></div><div className="t">{t}</div>
            <div className="ci num">95% CI {f(arr[1])} – {f(arr[2])}</div></div>)}
          <div className="kpi"><div className="v"><Tween value={summary.test.metrics.lift_at_10pct} format={(v) => `${v.toFixed(1)}×`} /></div>
            <div className="t">Churn rate in the riskiest 10%</div><div className="ci">vs the average customer</div></div>
          <div className="kpi"><div className="v"><Tween value={summary.test.coverage.overall} format={(v) => pct(v, 1)} /></div>
            <div className="t">Reliability coverage</div><div className="ci">target 90% (conformal sets)</div></div>
        </div>
        <div className="status"><Badge kind="observed" dark /> measured once on 1,500 sealed test customers ·
          <Prov>{summary.header.model} · sha {summary.header.model_sha256_16.slice(0, 8)}</Prov><br />{project.status}</div>
      </div>
    </header>
  )
}
