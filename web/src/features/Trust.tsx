import type { Summary } from '../lib/data'
import { pct } from '../lib/data'
import { palette } from '../content/project.config'
import { Badge, Bars, DotInterval, Prov } from '../components/ui'

const NAMES: Record<string, string> = { ebm: 'EBM (glass-box) ✔', hist_gradient_boosting: 'Gradient boosting', xgboost: 'XGBoost', random_forest: 'Random forest', logistic_regression: 'Logistic regression', decision_tree: 'Decision tree' }

export default function Trust({ s }: { s: Summary }) {
  const ci = s.test.ci, m = s.test.metrics
  const comp = [...s.comparison].sort((a: any, b: any) => b.roc_auc - a.roc_auc)
  const sub = s.subgroup_intervals?.rows?.filter((r: any) => r.metric === 'recall') || []
  const rel = s.reliability
  const [[tn, fp], [fn, tp]] = s.test.confusion
  return (
    <section className="block" id="trust">
      <div className="wrap">
        <div className="kicker">Can you trust it?</div>
        <h2 className="title">Performance, fairness, reliability and limits</h2>
        <p className="sub">Measured on 1,500 sealed test customers who were used exactly once, after every modelling choice had been made on separate validation data.</p>
        <div className="grid3">
          {[['Accuracy', m.accuracy, null, 'vs 79.6% for "nobody leaves"'], ['Precision', ci.precision[0], ci.precision], ['Recall', ci.recall[0], ci.recall], ['F1-score', ci.f1[0], ci.f1], ['ROC-AUC', ci.roc_auc[0], ci.roc_auc], ['PR-AUC', ci.pr_auc[0], ci.pr_auc]]
            .map(([t, v, c, note]: any) => <div className="card" key={t}><div className="cap" style={{ marginTop: 0 }}>{t}</div>
              <div style={{ fontSize: 30, fontWeight: 800, color: 'var(--strong)' }} className="num">{t.includes('AUC') || t === 'F1-score' ? v.toFixed(3) : pct(v, 1)}</div>
              <div className="cap">{c ? `95% CI ${t.includes('AUC') || t === 'F1-score' ? c[1].toFixed(3) : pct(c[1])} – ${t.includes('AUC') || t === 'F1-score' ? c[2].toFixed(3) : pct(c[2])}` : note}</div></div>)}
        </div>
        <p style={{ marginTop: 8 }}><Badge kind="observed" /> <Prov>threshold {pct(s.threshold, 1)} · confusion: {tp} leavers caught, {fp} false alarms, {fn} missed, {tn} correctly left alone</Prov></p>

        <div className="grid2" style={{ marginTop: 26 }}>
          <div className="card"><h3>Six models compared: the top four are statistically tied</h3>
            <Bars data={comp.map((c: any) => ({ label: NAMES[c.model], value: c.roc_auc, color: c.equivalent_to_best ? palette.navy : '#CBD5E0' }))} max={1} format={(v) => v.toFixed(3)} title="Validation ROC-AUC by model" />
            <div className="cap">Validation ROC-AUC. Highlighted bars = statistically tied with the best (the paired-bootstrap interval includes zero). The glass-box EBM was chosen: tied on accuracy, with the best Brier score and exact explanations.</div></div>
          <div className="card"><h3>Leavers caught, by group (95% intervals)</h3>
            {sub.length ? <DotInterval data={sub.map((r: any) => ({ label: `${r.attribute === 'AgeBand' ? 'Age ' : ''}${r.group} (n=${r.n})`, value: r.value, lo: r.ci_low, hi: r.ci_high, warn: r.small_group }))}
              min={0} max={1} format={(v) => pct(v)} title="Recall by subgroup with 95% intervals" /> : <p className="cap">Subgroup intervals not available.</p>}
            <div className="cap">⚠ small group (fewer than 150 customers): interpret with care. Recall is nearly equal for women and men. Gaps by age and country largely follow differences in actual churn rates.</div></div>
        </div>

        <div className="grid2" style={{ marginTop: 24 }}>
          <div className="card"><h3>The model knows when it is unsure</h3>
            {rel ? <><Bars data={[{ label: 'Flagged for review', value: rel.validation_flag_check.error_rate_flagged, color: palette.tiers['Very high'] }, { label: 'Not flagged', value: rel.validation_flag_check.error_rate_not_flagged, color: palette.good }]}
              max={0.6} title="Error rate for customers flagged for human review vs not" />
              <div className="cap">Error rate on validation data. {pct(rel.validation_flag_check.flagged_share)} of customers are flagged: either the 90% conformal set contains both outcomes, or equally good models disagree widely. Test coverage at 90%: {pct(rel.test_coverage_reporting_only['0.90'].coverage, 1)}.</div></>
              : <p className="cap">Reliability results not available.</p>}</div>
          <div className="card"><h3>Would we notice if customers changed?</h3>
            <table className="t"><thead><tr><th>Scenario</th><th>Largest PSI</th><th>Alarm?</th></tr></thead><tbody>
              {s.monitoring.scenarios.map((r: any) => <tr key={r.scenario}><td>{r.scenario}</td><td className="num">{r.max_feature_psi.toFixed(3)}</td><td>{r.max_feature_psi >= 0.1 ? '🔔 yes' : r.scenario.startsWith('no_change') ? '✓ quiet (correct)' : '✗ missed by PSI'}</td></tr>)}
            </tbody></table>
            <div className="cap"><Badge kind="simulated" /> Synthetic shifts of the monitoring batch. PSI missed the engagement drop that a statistical test caught, so monitoring should use both.</div></div>
        </div>

        <div className="card" style={{ marginTop: 24, borderLeft: `5px solid ${palette.amber}` }}>
          <h3>What this model cannot tell you</h3>
          <ul style={{ color: 'var(--muted)', lineHeight: 1.7, margin: '8px 0 0' }}>
            <li>It is one 2025 snapshot: no time-to-churn, and the monitoring batch is not a future period.</li>
            <li>Drivers are associations in observational data, not causes. What-ifs and counterfactuals show what the model would predict, not what an action would achieve.</li>
            <li>High risk ≠ savable. Measuring the effect of a retention offer needs a randomised experiment (uplift modelling).</li>
            <li>Customer value, costs and offer success rates are not in the data; any money figure is an assumption.</li>
            <li>The dataset is a widely used public benchmark; results need validation on a real portfolio. This says nothing about euro-area deposit flight.</li>
          </ul>
        </div>
      </div>
    </section>
  )
}
