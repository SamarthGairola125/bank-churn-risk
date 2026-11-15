import type { Point } from '../lib/data'
import { palette, riskColor } from '../content/project.config'

export type ColorBy = 'risk' | 'persona' | 'actual'

// Kept free of three.js so 2D views can use it without loading the 3D bundle.
export function colorOf(pt: Point, by: ColorBy, personaIndex: Record<string, number>) {
  if (by === 'risk') return riskColor(pt.p)
  if (by === 'actual') return pt.exited ? '#C0283E' : '#7FB3D5'
  if (pt.persona === 'Below risk threshold') return '#4A5A7A'
  return palette.personas[personaIndex[pt.persona] % palette.personas.length]
}
