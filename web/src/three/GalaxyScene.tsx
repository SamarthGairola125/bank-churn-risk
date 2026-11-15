import { Canvas, useFrame, type ThreeEvent } from '@react-three/fiber'
import { Html, OrbitControls } from '@react-three/drei'
import { useEffect, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import type { Point } from '../lib/data'
import { palette } from '../content/project.config'
import { colorOf, type ColorBy } from './colors'
import { groupLayout, type Group } from './layouts'

export type { ColorBy }

function dotTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 64
  const g = c.getContext('2d')!
  const grd = g.createRadialGradient(32, 32, 0, 32, 32, 32)
  grd.addColorStop(0, 'rgba(255,255,255,1)'); grd.addColorStop(0.55, 'rgba(255,255,255,0.95)'); grd.addColorStop(1, 'rgba(255,255,255,0)')
  g.fillStyle = grd; g.beginPath(); g.arc(32, 32, 32, 0, Math.PI * 2); g.fill()
  return new THREE.CanvasTexture(c)
}

function Cloud({ points, colorBy, personaIndex, onSelect, selected, layout, motion }: {
  points: Point[]; colorBy: ColorBy; personaIndex: Record<string, number>
  onSelect: (p: Point) => void; selected: Point | null; layout: 'pca' | 'personas'; motion: boolean }) {
  const tex = useMemo(dotTexture, [])
  const { targets, groups } = useMemo(() => {
    if (layout === 'pca') return { targets: points.map((p) => [p.x, p.y, p.z]), groups: [] as Group[] }
    return groupLayout(points)
  }, [points, layout])
  const geo = useMemo(() => {
    const g = new THREE.BufferGeometry()
    const pos = new Float32Array(points.length * 3), col = new Float32Array(points.length * 3)
    const c = new THREE.Color()
    points.forEach((p, i) => { pos.set([p.x, p.y, p.z], i * 3); c.set(colorOf(p, colorBy, personaIndex)); col.set([c.r, c.g, c.b], i * 3) })
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3))
    g.setAttribute('color', new THREE.BufferAttribute(col, 3))
    g.computeBoundingSphere()
    return g
  }, [points, colorBy, personaIndex])
  const settled = useRef(false)
  useEffect(() => { settled.current = false }, [targets])
  useFrame((_, dt) => {
    if (settled.current) return
    const pos = geo.attributes.position as THREE.BufferAttribute
    const arr = pos.array as Float32Array
    const k = motion ? Math.min(1, dt * 3.2) : 1          // reduced motion: jump straight to the new layout
    let maxD = 0
    for (let i = 0; i < targets.length; i++) for (let a = 0; a < 3; a++) {
      const j = i * 3 + a, d = targets[i][a] - arr[j]
      arr[j] += d * k; if (Math.abs(d) > maxD) maxD = Math.abs(d)
    }
    pos.needsUpdate = true
    if (maxD < 0.01) { settled.current = true; geo.computeBoundingSphere() }
  })
  const [hover, setHover] = useState<number | null>(null)
  const cur = (i: number): [number, number, number] => {
    const a = geo.attributes.position.array as Float32Array
    return [a[i * 3], a[i * 3 + 1], a[i * 3 + 2]]
  }
  const selIdx = selected ? points.findIndex((p) => p.k === selected.k) : -1
  const hp = hover !== null ? points[hover] : null
  return (
    <group>
      <points geometry={geo} onPointerMove={(e: ThreeEvent<PointerEvent>) => { e.stopPropagation(); setHover(e.index ?? null) }}
        onPointerOut={() => setHover(null)} onClick={(e) => { e.stopPropagation(); if (e.index !== undefined) onSelect(points[e.index]) }}>
        <pointsMaterial size={0.42} vertexColors map={tex} transparent alphaTest={0.25} depthWrite={false} sizeAttenuation />
      </points>
      {hp && <Html position={cur(hover!)} style={{ pointerEvents: 'none' }} zIndexRange={[10, 0]}>
        <div className="hud" style={{ position: 'static', whiteSpace: 'nowrap', transform: 'translate(12px,-50%)', fontSize: 12 }}>
          <b>{Math.round(hp.p * 100)}% risk</b> · {hp.age} y · {hp.geo} · {hp.products} product{hp.products > 1 ? 's' : ''} · {hp.active ? 'active' : 'inactive'}
          <div style={{ color: '#A0AEC0' }}>click for the full explanation</div>
        </div>
      </Html>}
      {selIdx >= 0 && <SelMarker get={() => cur(selIdx)} />}
      {groups.map((g) => <Html key={g.name} position={g.label} center style={{ pointerEvents: 'none' }} zIndexRange={[6, 0]}>
        <div style={{ textAlign: 'center', color: '#fff', fontSize: 12, whiteSpace: 'nowrap', textShadow: '0 1px 3px #000' }}>
          <b>{g.name}</b><br /><span style={{ color: '#CBD5E0' }}>n={g.n} · predicted {Math.round(g.meanP * 100)}% · observed {Math.round(g.observed * 100)}%</span>
        </div>
      </Html>)}
    </group>
  )
}

function SelMarker({ get }: { get: () => [number, number, number] }) {
  const ref = useRef<THREE.Mesh>(null)
  useFrame(() => { if (ref.current) ref.current.position.set(...get()) })
  return <mesh ref={ref}><sphereGeometry args={[0.55, 16, 16]} /><meshBasicMaterial color={palette.amber} wireframe /></mesh>
}

function Axes({ labels }: { labels: string[] }) {
  const L = 11.5
  const lines: [number[], string][] = [[[L, 0, 0], labels[0]], [[0, L, 0], labels[1]], [[0, 0, L], labels[2]]]
  return <group>
    {lines.map(([end, lab], i) => <group key={i}>
      <line>
        <bufferGeometry><bufferAttribute attach="attributes-position" args={[new Float32Array([0, 0, 0, ...end]), 3]} /></bufferGeometry>
        <lineBasicMaterial color="#5A6E94" />
      </line>
      <Html position={end as [number, number, number]} style={{ pointerEvents: 'none' }} zIndexRange={[5, 0]}>
        <div style={{ color: '#A0AEC0', fontSize: 11, whiteSpace: 'nowrap', transform: 'translate(4px,-50%)' }}>{lab}</div>
      </Html>
    </group>)}
  </group>
}

export default function GalaxyScene({ points, colorBy, personaIndex, onSelect, selected, motion, axisLabels, interactive = true,
  resetKey = 0, frameloop = 'always', layout = 'pca' }: {
  points: Point[]; colorBy: ColorBy; personaIndex: Record<string, number>; onSelect: (p: Point) => void
  selected: Point | null; motion: boolean; axisLabels?: string[]; interactive?: boolean; resetKey?: number
  frameloop?: 'always' | 'never'; layout?: 'pca' | 'personas' }) {
  return (
    <Canvas frameloop={frameloop} camera={{ position: [18, 12, 22], fov: 45 }} dpr={[1, 1.75]} raycaster={{ params: { Points: { threshold: 0.3 } } as any }}
      onCreated={({ gl }) => gl.setClearColor(new THREE.Color(0x000000), 0)} role="img" aria-label="3D scatter of held-out customers">
      <ambientLight intensity={0.8} />
      <Cloud points={points} colorBy={colorBy} personaIndex={personaIndex} onSelect={onSelect} selected={selected} layout={layout} motion={motion} />
      {axisLabels && layout === 'pca' && <Axes labels={axisLabels} />}
      <OrbitControls key={resetKey} enableDamping autoRotate={motion} autoRotateSpeed={0.35}
        enablePan={interactive} enableZoom={interactive} minDistance={8} maxDistance={60} />
    </Canvas>
  )
}
