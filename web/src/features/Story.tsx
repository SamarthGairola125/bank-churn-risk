import type { Summary } from '../lib/data'
import { pct } from '../lib/data'
import { palette } from '../content/project.config'
import { Badge, Bars, DotInterval, Heatmap, IconArray } from '../components/ui'

export default function Story({ s }: { s: Summary }) {
  const seg = s.segments
  const rate = s.dataset.churn_rate
  const prod = seg.NumOfProducts.map((d: any) => ({ label: `${d.NumOfProducts} product${d.NumOfProducts === '1' ? '' : 's'}`, value: d.churn_rate, n: d.n, lo: d.ci_low, hi: d.ci_high,
    color: d.churn_rate > 0.5 ? palette.tiers['Very high'] : d.churn_rate < 0.1 ? palette.good : palette.navy }))
  const geo = seg.Geography.map((d: any) => ({ label: d.Geography, value: d.churn_rate, n: d.n, lo: d.ci_low, hi: d.ci_high, color: d.Geography === 'Germany' ? palette.amber : palette.navy }))
  const bands = ['18-30', '31-40', '41-50', '51-60', '61+']
  const aa = s.age_activity
  const zor = s.zero_balance.odds_ratios
  const zlabels: Record<string, string> = { raw: 'Raw comparison', '+ country': '+ hold country fixed', '+ country + products': '+ hold products fixed', '+ all main effects': '+ hold everything fixed' }
  const lr = s.ablation.filter((a: any) => a.model === 'logistic_regression')
  const brief = ['BalanceToSalaryRatio', 'ProductDensity', 'EngagementProduct', 'AgeTenure']
  const age61 = aa['61+']
  return (
    <section className="block" id="story">
      <div className="wrap">
        <div className="kicker">The story in six findings</div>
        <h2 className="title">What the data says about who leaves</h2>
        <p className="sub">Each finding comes from the 6,000 training customers, tested against a hypothesis written down before the analysis. Rates show sample sizes and 95% intervals. These are associations, not proven causes.</p>

        <article className="finding">
          <div><div className="n">01 · THE BASE RATE</div>
            <h3>About {Math.round(rate * 100)} in 100 customers left the bank</h3>
            <p>A model that predicts "nobody leaves" would already be about {pct(1 - rate)} accurate, which is why this project judges models on ranking, probability quality and campaign value rather than accuracy alone.</p>
            <Badge kind="observed" /></div>
          <div className="card" style={{ display: 'flex', gap: 22, alignItems: 'center', flexWrap: 'wrap' }}>
            <IconArray p={rate} color={palette.tiers['Very high']} size={18} label={`${Math.round(rate * 100)} of 100 customers left`} />
            <div><div style={{ fontSize: 44, fontWeight: 800, color: 'var(--strong)' }}>{pct(rate, 1)}</div><div className="cap">2,037 of 10,000 customers churned</div></div>
          </div>
        </article>

        <article className="finding">
          <div><div className="n">02 · PRODUCT HOLDING</div>
            <h3>Two products is the safest; three or more almost always leave</h3>
            <p>Churn is U-shaped in product count. The 3- and 4-product groups are small (look at <i>n</i>), so their rates are fragile. They may point to over-selling, or to how the data was recorded. Either way, more cross-selling is not the answer.</p>
            <Badge kind="observed" /></div>
          <div className="card"><Bars data={prod} max={1} title="Churn rate by number of products, training customers" />
            <div className="cap">Bars start at zero; black lines are 95% intervals.</div></div>
        </article>

        <article className="finding">
          <div><div className="n">03 · RELATIONSHIP FRAGILITY</div>
            <h3>Inactivity matters most in later life</h3>
            <p>Among customers aged 61+, {pct(age61['0'])} of inactive members left, against {pct(age61['1'])} of active ones. For the under-30s the gap is small. Engagement is the lever that changes most with age.</p>
            <Badge kind="observed" /></div>
          <div className="card"><Heatmap rows={['Inactive', 'Active']} cols={bands} values={[bands.map((b) => aa[b]['0']), bands.map((b) => aa[b]['1'])]} title="Churn rate by age band and activity" /></div>
        </article>

        <article className="finding">
          <div><div className="n">04 · GEOGRAPHY</div>
            <h3>German customers leave about twice as often</h3>
            <p>Germany's churn rate is roughly double that of France and Spain. The data cannot say why: it has no information on competition, pricing or service in each country.</p>
            <Badge kind="observed" /></div>
          <div className="card"><Bars data={geo} max={0.45} title="Churn rate by country" /></div>
        </article>

        <article className="finding">
          <div><div className="n">05 · THE PARADOX</div>
            <h3>Zero-balance customers look safer. They aren't.</h3>
            <p>Raw data says customers with a zero balance churn less. But Germany, the highest-churn country, has <b>no</b> zero-balance customers, and most zero-balance customers hold two products, the safest group. Compare like with like and the direction reverses: an odds ratio above 1 means <i>higher</i> churn. This is a Simpson's paradox, and a warning about single-variable dashboards.</p>
            <Badge kind="observed" /></div>
          <div className="card"><DotInterval data={Object.entries(zor).map(([k, v]: any) => ({ label: zlabels[k] || k, value: v.odds_ratio, lo: v.ci_low, hi: v.ci_high }))}
            min={0.3} max={1.9} ref={1} refLabel="no difference (odds ratio = 1)" format={(v) => v.toFixed(2)} title="Odds ratio of churn, zero vs positive balance" />
            <div className="cap">Left of the dashed line: zero balance looks safer. Right: riskier.</div></div>
        </article>

        <article className="finding">
          <div><div className="n">06 · TESTING THE BRIEF</div>
            <h3>The four prescribed features added nothing; two new ones did</h3>
            <p>Every engineered feature was tested by adding it to a logistic regression with 5-fold cross-validation. The brief's four features moved accuracy by less than 0.002. A "3+ products" flag and an "age if inactive" interaction, both suggested by the findings above, lifted it substantially.</p>
            <Badge kind="observed" /></div>
          <div className="card"><Bars data={lr.map((a: any) => { const f = a.config.slice(2); return { label: f, value: Math.max(a.delta_auc_vs_raw, 0), color: brief.includes(f) ? '#A0AEC0' : palette.amber } })}
            format={(v) => (v >= 0.0005 ? `+${v.toFixed(3)}` : '≈ 0')} title="Gain in cross-validated ROC-AUC when each feature is added" />
            <div className="cap">Grey = features from the brief. Amber = features derived from the analysis.</div></div>
        </article>
      </div>
    </section>
  )
}
