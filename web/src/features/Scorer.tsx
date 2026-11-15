import { useState } from 'react'
import { project, riskColor } from '../content/project.config'
import { pct } from '../lib/data'
import { Badge, IconArray, Prov } from '../components/ui'

type Form = Record<string, string | number>
const DEFAULT: Form = { CreditScore: 650, Geography: 'Germany', Gender: 'Female', Age: 52, Tenure: 4, Balance: 115000, NumOfProducts: 1, HasCrCard: 1, IsActiveMember: 0, EstimatedSalary: 90000 }
const FIELDS: [string, string, any][] = [
  ['Geography', 'Country', ['France', 'Germany', 'Spain']], ['Gender', 'Gender', ['Female', 'Male']],
  ['Age', 'Age (18–92)', [18, 92]], ['Tenure', 'Years with bank (0–10)', [0, 10]],
  ['NumOfProducts', 'Products (1–4)', [1, 4]], ['IsActiveMember', 'Active member', [['Yes', 1], ['No', 0]]],
  ['HasCrCard', 'Credit card', [['Yes', 1], ['No', 0]]], ['Balance', 'Balance € (0–260,000)', [0, 260000]],
  ['EstimatedSalary', 'Est. salary € (0–200,000)', [0, 200000]], ['CreditScore', 'Credit score (350–850)', [350, 850]],
]

export default function Scorer() {
  const [f, setF] = useState<Form>(DEFAULT)
  const [res, setRes] = useState<any>(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const api = project.apiUrl.replace(/\/$/, '')
  const body = () => Object.fromEntries(Object.entries(f).map(([k, v]) => [k, ['Geography', 'Gender'].includes(k) ? v : Number(v)]))
  async function score() {
    setBusy(true); setErr('')
    try {
      const post = (path: string) => fetch(`${api}${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body()) })
        .then(async (r) => { if (!r.ok) throw new Error(r.status === 422 ? 'Some inputs are outside the allowed range.' : `API error ${r.status}`); return r.json() })
      const [p, e, c] = await Promise.all([post('/predict'), post('/explain'), post('/counterfactuals')])
      setRes({ p, e, c })
    } catch (x: any) { setErr(x.message || 'Could not reach the scoring API.') } finally { setBusy(false) }
  }
  return (
    <section className="block" id="score">
      <div className="wrap">
        <div className="kicker">Score a customer</div>
        <h2 className="title">Live scoring through the same model</h2>
        <p className="sub">Predictions are never re-implemented in the browser. They come from the one Python inference pipeline, through the API, or in the Streamlit app.</p>
        {!api ? (
          <div className="grid2">
            <div className="card"><h3>Live scoring is in the Streamlit app</h3>
              <p className="cap" style={{ fontSize: 15 }}>This showcase runs as a static site. To score any customer you type in, with explanations, counterfactuals and the campaign planner, open the Streamlit app, which uses the identical model.</p>
              {project.streamlitUrl ? <a className="btn primary" href={project.streamlitUrl} target="_blank" rel="noreferrer">Open the Streamlit app ↗</a>
                : <p className="cap">Set <code>VITE_STREAMLIT_URL</code> when building to show a direct link.</p>}</div>
            <div className="card"><h3>Or inspect a real scored customer</h3>
              <p className="cap" style={{ fontSize: 15 }}>Every point in the <a href="#galaxy">Record Galaxy</a> carries its real model score and explanation. Click any one.</p>
              <p className="cap">Developers: run <code>uvicorn api.main:app</code> and build with <code>VITE_API_URL</code> to enable live scoring here.</p></div>
          </div>
        ) : (
          <div className="grid2">
            <div className="card">
              <div className="form">
                {FIELDS.map(([k, label, opt]) => <label key={k}>{label}
                  {Array.isArray(opt) && typeof opt[0] === 'string' ? <select value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })}>{opt.map((o: string) => <option key={o}>{o}</option>)}</select>
                    : Array.isArray(opt[0]) ? <select value={f[k]} onChange={(e) => setF({ ...f, [k]: Number(e.target.value) })}>{opt.map(([l, v]: any) => <option key={l} value={v}>{l}</option>)}</select>
                      : <input type="number" min={opt[0]} max={opt[1]} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} />}
                </label>)}
              </div>
              <button className="btn primary" style={{ marginTop: 14 }} onClick={score} disabled={busy}>{busy ? 'Scoring…' : 'Score this customer'}</button>
              {err && <div className="err" style={{ marginTop: 10 }} role="alert">{err} Your inputs were kept; check them and try again.</div>}
            </div>
            <div className="card" aria-live="polite">
              {!res ? <p className="cap">Fill in the form and press <b>Score</b>.</p> : <div className="fade">
                <div style={{ display: 'flex', gap: 18, alignItems: 'center', flexWrap: 'wrap' }}>
                  <div><div style={{ fontSize: 52, fontWeight: 800, color: riskColor(res.p.churn_probability) }}>{pct(res.p.churn_probability)}</div>
                    <div>{res.p.risk_tier} risk · flag <b>{res.p.churn_flag ? 'YES' : 'NO'}</b> · {res.p.natural_frequency}</div>
                    <div style={{ marginTop: 4 }}><Badge kind="estimated" /> <Prov>{res.p.provenance.model} · sha {res.p.provenance.model_sha256_16.slice(0, 8)}</Prov></div></div>
                  <IconArray p={res.p.churn_probability} size={11} />
                </div>
                <h3 style={{ marginTop: 14 }}>Why</h3>
                {res.e.terms.map((t: any) => <div className="drv" key={t.term}><span style={{ flex: 1 }}>{t.term}</span><b style={{ color: t.log_odds > 0 ? '#9B1C31' : '#2F7D5B' }}>{t.log_odds > 0 ? '▲' : '▼'} {Math.abs(t.log_odds).toFixed(2)}</b></div>)}
                <h3 style={{ marginTop: 14 }}>Smallest realistic changes to clear the flag</h3>
                {res.p.churn_flag === 0 ? <p className="cap">Already below the threshold.</p> : res.c.counterfactuals.length === 0 ? <p className="cap">No realistic action clears the flag in the model; consider a relationship-manager review.</p>
                  : res.c.counterfactuals.map((c: any, i: number) => <div key={i} className="drv">Option {i + 1}: {c.changes.join(' + ')} → <b>{pct(c.p_after)}</b></div>)}
                <p className="cap">{res.c.note}</p>
              </div>}
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
