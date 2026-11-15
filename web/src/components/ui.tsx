import { createContext, useContext, useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { palette, riskColor } from '../content/project.config'
import { pct } from '../lib/data'

// ---- global view settings (motion + 2D mode)
export const Settings = createContext({ motion: true, mode2d: false })
export const useSettings = () => useContext(Settings)

// ---- four-badge honesty system
const BADGES = {
  observed: ['●', 'Observed', 'var(--b-observed)', 'Measured in the data or on held-out customers'],
  estimated: ['◆', 'Model estimate', 'var(--b-estimated)', 'Produced by the trained model'],
  assumed: ['▲', 'Your assumption', 'var(--b-assumed)', 'An input you set; not in the dataset'],
  simulated: ['■', 'Simulated', 'var(--b-simulated)', 'A synthetic scenario, not real data'],
} as const
export function Badge({ kind, dark = false }: { kind: keyof typeof BADGES; dark?: boolean }) {
  const [sym, label, color, tip] = BADGES[kind]
  return <span className="badge" style={{ color: dark ? '#E2E8F0' : color }} title={tip}>{sym} {label}</span>
}
export const Prov = ({ children }: { children: ReactNode }) => <span className="prov">{children}</span>

// ---- animated number (exact final value; instant when motion is off)
export function Tween({ value, format }: { value: number; format: (v: number) => string }) {
  const { motion } = useSettings()
  const [v, setV] = useState(motion ? 0 : value)
  const from = useRef(0)
  useEffect(() => {
    if (!motion) { setV(value); return }
    const start = performance.now(), a = from.current, dur = 700
    let raf = 0
    const step = (t: number) => {
      const k = Math.min(1, (t - start) / dur), e = 1 - Math.pow(1 - k, 3)
      setV(a + (value - a) * e)
      if (k < 1) raf = requestAnimationFrame(step); else from.current = value
    }
    raf = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf)
  }, [value, motion])
  return <span className="num">{format(v)}</span>
}

// ---- icon array: probability as "x in 100"
export function IconArray({ p, color, size = 13, rest = '#D5DCE6', label }: { p: number; color?: string; size?: number; rest?: string; label?: string }) {
  const k = Math.round(p * 100)
  const c = color || riskColor(p)
  return (
    <figure style={{ margin: 0 }} role="img" aria-label={label || `${k} out of 100 similar customers`}>
      <svg width={size * 10 + 18} height={size * 10 + 18} role="img">
        <title>{`${k} out of 100`}</title>
        {Array.from({ length: 100 }, (_, i) => {
          const col = i % 10, row = Math.floor(i / 10)
          const x = col * (size + 2) + 1, y = row * (size + 2) + 1
          return <g key={i} transform={`translate(${x},${y})`}>
            <circle cx={size / 2} cy={size * 0.3} r={size * 0.22} fill={i < k ? c : rest} />
            <path d={`M${size * 0.15} ${size} Q${size / 2} ${size * 0.42} ${size * 0.85} ${size} Z`} fill={i < k ? c : rest} />
          </g>
        })}
      </svg>
    </figure>
  )
}

// ---- horizontal bars with zero baseline, labels, n and optional CI
export type BarDatum = { label: string; value: number; n?: number; lo?: number; hi?: number; color?: string; note?: string }
export function Bars({ data, max, format = (v) => pct(v), height = 30, dark = false, title }: { data: BarDatum[]; max?: number; format?: (v: number) => string; height?: number; dark?: boolean; title: string }) {
  const m = max ?? Math.max(...data.map((d) => d.hi ?? d.value)) * 1.08
  const W = 560, L = 150, R = 120
  return (
    <svg viewBox={`0 0 ${W} ${data.length * height + 8}`} width="100%" role="img" aria-label={title}>
      <title>{title}</title>
      {data.map((d, i) => {
        const y = i * height + 4, w = ((W - L - R) * d.value) / m
        return <g key={d.label}>
          <text x={L - 8} y={y + height / 2 + 4} textAnchor="end" fontSize="12.5" fill={dark ? '#E2E8F0' : '#2D3748'}>{d.label}</text>
          <rect x={L} y={y + 5} width={Math.max(w, 1)} height={height - 12} rx="4" fill={d.color || palette.navy} />
          {d.lo !== undefined && d.hi !== undefined && <line x1={L + ((W - L - R) * d.lo) / m} x2={L + ((W - L - R) * d.hi) / m} y1={y + height / 2} y2={y + height / 2} stroke={dark ? '#fff' : '#1A202C'} strokeWidth="1.5" />}
          <text x={L + w + 6} y={y + height / 2 + 4} fontSize="12" fill={dark ? '#fff' : '#1A202C'} fontWeight="700">{format(d.value)}
            {d.n !== undefined && <tspan fontWeight="400" fill={dark ? '#A0AEC0' : '#718096'}>{`  n=${d.n.toLocaleString('en-GB')}`}</tspan>}</text>
        </g>
      })}
      <line x1={L} x2={L} y1={2} y2={data.length * height + 4} stroke={dark ? '#4A5568' : '#CBD5E0'} />
    </svg>
  )
}

// ---- heatmap with values and n
export function Heatmap({ rows, cols, values, counts, title }: { rows: string[]; cols: string[]; values: number[][]; counts?: number[][]; title: string }) {
  const cw = 86, ch = 54, L = 86, T = 24
  return (
    <svg viewBox={`0 0 ${L + cols.length * cw} ${T + rows.length * ch + 4}`} width="100%" role="img" aria-label={title}>
      <title>{title}</title>
      {cols.map((c, j) => <text key={c} x={L + j * cw + cw / 2} y={16} textAnchor="middle" fontSize="12" fill="#4A5568">{c}</text>)}
      {rows.map((r, i) => <g key={r}>
        <text x={L - 8} y={T + i * ch + ch / 2 + 4} textAnchor="end" fontSize="12.5" fill="#2D3748">{r}</text>
        {cols.map((c, j) => {
          const v = values[i][j]
          return <g key={c}>
            <rect x={L + j * cw + 2} y={T + i * ch + 2} width={cw - 4} height={ch - 4} rx="6" fill={riskColor(v)} />
            <text x={L + j * cw + cw / 2} y={T + i * ch + ch / 2 + 1} textAnchor="middle" fontSize="15" fontWeight="800" fill={v > 0.3 ? '#fff' : '#0F1E3D'}>{pct(v)}</text>
            {counts && <text x={L + j * cw + cw / 2} y={T + i * ch + ch / 2 + 16} textAnchor="middle" fontSize="10.5" fill={v > 0.3 ? '#FFF5E6' : '#2D3748'}>n={counts[i][j]}</text>}
          </g>
        })}
      </g>)}
    </svg>
  )
}

// ---- dot-and-interval plot (fairness, odds ratios)
export function DotInterval({ data, min, max, ref, format, title, refLabel }: { data: { label: string; value: number; lo: number; hi: number; warn?: boolean }[]; min: number; max: number; ref?: number; format: (v: number) => string; title: string; refLabel?: string }) {
  const W = 520, L = 170, R = 60, h = 34
  const x = (v: number) => L + ((v - min) / (max - min)) * (W - L - R)
  return (
    <svg viewBox={`0 0 ${W} ${data.length * h + 26}`} width="100%" role="img" aria-label={title}>
      <title>{title}</title>
      {ref !== undefined && <g><line x1={x(ref)} x2={x(ref)} y1={0} y2={data.length * h + 6} stroke="#A0AEC0" strokeDasharray="4 4" />
        {refLabel && <text x={x(ref)} y={data.length * h + 20} textAnchor="middle" fontSize="11" fill="#718096">{refLabel}</text>}</g>}
      {data.map((d, i) => {
        const y = i * h + h / 2
        return <g key={d.label}>
          <text x={L - 10} y={y + 4} textAnchor="end" fontSize="12.5" fill="#2D3748">{d.label}{d.warn ? ' ⚠' : ''}</text>
          <line x1={x(d.lo)} x2={x(d.hi)} y1={y} y2={y} stroke={palette.navy} strokeWidth="2.5" strokeLinecap="round" />
          <circle cx={x(d.value)} cy={y} r="6" fill={palette.amber} stroke={palette.navy} strokeWidth="1.5" />
          <text x={x(d.hi) + 8} y={y + 4} fontSize="11.5" fill="#1A202C" fontWeight="700">{format(d.value)}</text>
        </g>
      })}
    </svg>
  )
}

export function Loading({ what }: { what: string }) { return <div className="loading" role="status">Loading {what}…</div> }
export function ErrorBox({ msg }: { msg: string }) { return <div className="err" role="alert"><b>Could not load data.</b> {msg}. Rebuild with <code>python -m scripts.build_web_artifacts</code>.</div> }

// ---- error boundary: a failing 3D scene must never take the page down
import { Component } from 'react'
export class SceneBoundary extends Component<{ children: ReactNode; label: string }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  componentDidCatch(e: unknown) { console.warn(`[${this.props.label}] 3D scene failed, showing fallback`, e) }
  render() {
    return this.state.failed
      ? <div className="fallback">The 3D view could not start on this device. Use <b>2D mode</b> in the top bar for the exact same data.</div>
      : this.props.children
  }
}
