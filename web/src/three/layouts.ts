import type { Point } from '../lib/data'

export type Group = { name: string; n: number; meanP: number; observed: number; label: [number, number, number] }

// Archetype Constellations: each persona becomes its own cluster on a ring. Inside a cluster the
// customers keep their PCA shape (scaled down), so neighbours stay neighbours. Pure presentation
// maths: no model logic runs here; personas were assigned in Python by the saved persona model.
export function groupLayout(points: Point[]) {
  const names = Array.from(new Set(points.map((p) => p.persona))).sort((a, b) =>
    a === 'Below risk threshold' ? 1 : b === 'Below risk threshold' ? -1 : a.localeCompare(b))
  // 2 × 2 grid of high-risk archetypes above the large below-threshold mass, so every group is
  // visible from the default camera (a ring hid one group behind the controls panel)
  const centres: Record<string, [number, number, number]> = {}
  const hi = names.filter((n) => n !== 'Below risk threshold')
  hi.forEach((n, i) => { centres[n] = [(i % 2 ? 6.5 : -6.5), (i < 2 ? 7 : 1), 0] })
  if (names.includes('Below risk threshold')) centres['Below risk threshold'] = [0, -7.5, 0]
  const targets = points.map((p) => {
    const c = centres[p.persona], s = p.persona === 'Below risk threshold' ? 0.42 : 0.3
    return [c[0] + p.x * s, c[1] + p.y * s, c[2] + p.z * s]
  })
  const groups: Group[] = names.map((n) => {
    const m = points.filter((p) => p.persona === n)
    const c = centres[n]
    return { name: n === 'Below risk threshold' ? 'Below the risk threshold' : n, n: m.length,
      meanP: m.reduce((a, p) => a + p.p, 0) / Math.max(m.length, 1), observed: m.reduce((a, p) => a + p.exited, 0) / Math.max(m.length, 1),
      label: [c[0], c[1] + (n === 'Below risk threshold' ? 5 : 3.3), c[2]] }
  })
  return { targets, groups }
}
