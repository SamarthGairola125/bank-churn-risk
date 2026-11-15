// All project-specific wording lives here, so components stay domain-neutral.
export const project = {
  name: 'Churn Risk Intelligence',
  tagline: 'Which bank customers are about to leave, why, and who to call first.',
  recordNoun: 'customer',
  recordNounPlural: 'customers',
  outcome: 'leave the bank',
  status: 'Data science internship project (Unified Mentor; client brief: European Central Bank). Public benchmark data. Not an official ECB system.',
  streamlitUrl: import.meta.env.VITE_STREAMLIT_URL || '',
  apiUrl: import.meta.env.VITE_API_URL || '',
  repoNote: 'Code, notebooks, research paper and executive summary are in the project repository.',
}

// Institutional Calm palette. Risk scale runs light steel blue -> amber -> crimson, so it differs in
// lightness as well as hue (readable with colour-vision deficiency) and stands out on deep navy.
export const palette = {
  navy: '#0F1E3D', navy2: '#16294F', ink: '#1A202C', paper: '#F7F8FA', amber: '#E0A100', amberText: '#8A6100',
  muted: '#4A5568', line: '#E2E8F0', good: '#2F7D5B', bad: '#9B1C31',
  tiers: { Low: '#7FB3D5', Medium: '#E0A100', High: '#D9622B', 'Very high': '#C0283E' } as Record<string, string>,
  personas: ['#7FB3D5', '#E0A100', '#B794F4', '#68D391', '#F687B3'],
}

export function riskColor(p: number): string {
  // piecewise-linear through 3 stops; returns hex
  const stops: [number, number[]][] = [[0, [127, 179, 213]], [0.35, [224, 161, 0]], [1, [192, 40, 62]]]
  for (let i = 1; i < stops.length; i++) {
    if (p <= stops[i][0]) {
      const [p0, c0] = stops[i - 1], [p1, c1] = stops[i]
      const t = (p - p0) / (p1 - p0)
      const c = c0.map((v, j) => Math.round(v + t * (c1[j] - v)))
      return '#' + c.map((v) => v.toString(16).padStart(2, '0')).join('')
    }
  }
  return '#c0283e'
}
