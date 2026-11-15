import { useEffect, useState } from 'react'

export type Header = { generated_at: string; model: string; model_sha256_16: string; split_sha256_16: string; partition: string; script: string }
export type Driver = { text: string; v: number }
export type Point = { k: number; x: number; y: number; z: number; p: number; tier: string; persona: string; exited: number; part: string;
  age: number; geo: string; gender: string; products: number; active: number; balance: number; tenure: number; credit: number; drivers: Driver[]; m: number[] }
export type Galaxy = { models: string[]; model_labels: string[]; tied_models: string[]; header: Header; note: string; threshold: number; tiers: [number, number, string][]; axes: { axis: string; explained_variance: number; top_inputs: string[] }[]; points: Point[] }
export type Terrain = { header: Header; note: string; fixed_inputs: Record<string, number>; age: number[]; balance: number[]; threshold: number;
  grids: { geo: string; gender: string; active: number; products: number; z: number[] }[] }
export type Summary = any

const cache: Record<string, Promise<any>> = {}
export function load<T>(name: string): Promise<T> {
  if (!cache[name]) {
    cache[name] = fetch(`./data/${name}.json`).then((r) => {
      if (!r.ok) throw new Error(`Could not load ${name}.json (${r.status})`)
      return r.json()
    })
  }
  return cache[name]
}

// enabled=false defers the download (large files load only when their section is near the screen)
export function useData<T>(name: string, enabled = true): { data?: T; error?: string } {
  const [state, set] = useState<{ data?: T; error?: string }>({})
  useEffect(() => {
    if (!enabled) return
    let live = true
    load<T>(name).then((d) => live && set({ data: d })).catch((e) => live && set({ error: String(e.message || e) }))
    return () => { live = false }
  }, [name, enabled])
  return state
}

export const pct = (v: number, d = 0) => `${(v * 100).toFixed(d)}%`
export const eur = (v: number) => `€${Math.round(v).toLocaleString('en-GB')}`
export const num = (v: number, d = 3) => v.toFixed(d)

export function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
}

export function webglAvailable(): boolean {
  try {
    const c = document.createElement('canvas')
    return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl')))
  } catch { return false }
}
