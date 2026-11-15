import { Canvas, type ThreeEvent } from '@react-three/fiber'
import { Html, OrbitControls } from '@react-three/drei'
import { useMemo, useState } from 'react'
import * as THREE from 'three'
import { riskColor } from '../content/project.config'

const W = 22, D = 16, H = 8   // scene size: age along x, balance along z, risk (0-1) along y

export default function TerrainScene({ z, ages, balances, threshold, motion, resetKey = 0, frameloop = 'always' }: {
  z: number[]; ages: number[]; balances: number[]; threshold: number; motion: boolean; resetKey?: number; frameloop?: 'always' | 'never' }) {
  const nx = ages.length, nz = balances.length
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(W, D, nx - 1, nz - 1)
    g.rotateX(-Math.PI / 2)
    const pos = g.attributes.position as THREE.BufferAttribute
    const col = new Float32Array(pos.count * 3)
    const c = new THREE.Color()
    // PlaneGeometry vertices run row by row from the far edge; row j -> balance index (nz-1-j)
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      const v = j * nx + i, bi = nz - 1 - j
      const p = z[bi * nx + i]
      pos.setY(v, p * H)
      c.set(riskColor(p)); col.set([c.r, c.g, c.b], v * 3)
    }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3))
    g.computeVertexNormals()
    return g
  }, [z, nx, nz])
  const [hover, setHover] = useState<{ x: number; y: number; zz: number; age: number; bal: number; p: number } | null>(null)
  const onMove = (e: ThreeEvent<PointerEvent>) => {
    e.stopPropagation()
    const i = Math.round(((e.point.x + W / 2) / W) * (nx - 1)), j = Math.round(((e.point.z + D / 2) / D) * (nz - 1))
    if (i < 0 || i >= nx || j < 0 || j >= nz) return
    const bi = nz - 1 - j, p = z[bi * nx + i]
    setHover({ x: e.point.x, y: p * H, zz: e.point.z, age: ages[i], bal: balances[bi], p })
  }
  const lbl = (pos: [number, number, number], text: string) => (
    <Html position={pos} style={{ pointerEvents: 'none' }} zIndexRange={[5, 0]}>
      <div style={{ color: '#CBD5E0', fontSize: 11.5, whiteSpace: 'nowrap', transform: 'translate(-50%,-50%)' }}>{text}</div>
    </Html>)
  return (
    <Canvas frameloop={frameloop} camera={{ position: [28, 18, 26], fov: 42 }} dpr={[1, 1.75]} onCreated={({ gl }) => gl.setClearColor(0x000000, 0)}
      role="img" aria-label="3D risk surface over age and balance">
      <ambientLight intensity={0.55} />
      <directionalLight position={[10, 20, 8]} intensity={1.1} />
      <directionalLight position={[-12, 8, -10]} intensity={0.35} />
      <mesh geometry={geo} onPointerMove={onMove} onPointerOut={() => setHover(null)}>
        <meshStandardMaterial vertexColors side={THREE.DoubleSide} roughness={0.65} metalness={0.05} />
      </mesh>
      <mesh position={[0, threshold * H, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[W + 1, D + 1]} />
        <meshBasicMaterial color="#E0A100" transparent opacity={0.22} side={THREE.DoubleSide} depthWrite={false} />
      </mesh>
      <gridHelper args={[W, 10, '#3B4F7A', '#24365C']} position={[0, -0.01, 0]} scale={[1, 1, D / W]} />
      {lbl([-W / 2, -0.6, D / 2 + 1.2], `age ${ages[0]}`)}{lbl([W / 2, -0.6, D / 2 + 1.2], `age ${ages[nx - 1]}`)}
      {lbl([0, -0.6, D / 2 + 2], 'AGE →')}
      {lbl([-W / 2 - 1.8, -0.6, D / 2], '€0')}{lbl([-W / 2 - 1.8, -0.6, -D / 2], `€${balances[nz - 1] / 1000}k`)}
      {lbl([-W / 2 - 3, -0.6, 0], 'BALANCE →')}
      {lbl([-W / 2 - 2, threshold * H, -D / 2], `flag threshold ${Math.round(threshold * 100)}%`)}
      {hover && <Html position={[hover.x, hover.y + 0.4, hover.zz]} style={{ pointerEvents: 'none' }} zIndexRange={[10, 0]}>
        <div className="hud" style={{ position: 'static', whiteSpace: 'nowrap', transform: 'translate(10px,-100%)', fontSize: 12 }}>
          <b>{(hover.p * 100).toFixed(1)}%</b> predicted churn · age {hover.age} · balance €{hover.bal.toLocaleString('en-GB')}
        </div>
      </Html>}
      <OrbitControls key={resetKey} enableDamping autoRotate={motion} autoRotateSpeed={0.3} minDistance={12} maxDistance={55}
        maxPolarAngle={Math.PI / 2.05} target={[5, 2, 0]} />
    </Canvas>
  )
}
