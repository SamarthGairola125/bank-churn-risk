import { Canvas } from '@react-three/fiber'
import { Html, OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import { riskColor } from '../content/project.config'

// Model Ensemble Orbit: six models orbit one customer. Height on the central axis = that model's
// predicted probability (0–100%), so heights are directly comparable; the amber ring marks the threshold.
const H = 8, R = 6
export default function OrbitScene({ probs, labels, tied, threshold, motion, frameloop = 'always', resetKey = 0 }: {
  probs: number[]; labels: string[]; tied: boolean[]; threshold: number; motion: boolean; frameloop?: 'always' | 'never'; resetKey?: number }) {
  return (
    <Canvas frameloop={frameloop} camera={{ position: [13, 9, 13], fov: 42 }} dpr={[1, 1.75]} onCreated={({ gl }) => gl.setClearColor(0x000000, 0)}
      role="img" aria-label="Six models' predictions for the selected customer">
      <ambientLight intensity={0.7} /><directionalLight position={[8, 14, 6]} intensity={0.9} />
      {/* central probability axis */}
      <mesh position={[0, H / 2, 0]}><cylinderGeometry args={[0.06, 0.06, H, 8]} /><meshBasicMaterial color="#5A6E94" /></mesh>
      {[0, 0.25, 0.5, 0.75, 1].map((t) => <Html key={t} position={[0, t * H, 0]} center style={{ pointerEvents: 'none' }} zIndexRange={[4, 0]}>
        <div style={{ color: '#A0AEC0', fontSize: 10.5, transform: 'translateX(-22px)' }}>{t * 100}%</div></Html>)}
      {/* threshold ring */}
      <mesh position={[0, threshold * H, 0]} rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[R, 0.04, 8, 96]} /><meshBasicMaterial color="#E0A100" /></mesh>
      <mesh position={[0, threshold * H, 0]} rotation={[-Math.PI / 2, 0, 0]}><circleGeometry args={[R, 64]} />
        <meshBasicMaterial color="#E0A100" transparent opacity={0.08} side={THREE.DoubleSide} depthWrite={false} /></mesh>
      {probs.map((p, i) => {
        const a = (i / probs.length) * Math.PI * 2, x = Math.cos(a) * R, z = Math.sin(a) * R, y = p * H
        return <group key={i}>
          <mesh position={[x, y / 2, z]}><cylinderGeometry args={[0.03, 0.03, Math.max(y, 0.01), 6]} /><meshBasicMaterial color="#3B4F7A" /></mesh>
          <mesh position={[x, y, z]}><sphereGeometry args={[tied[i] ? 0.45 : 0.32, 24, 24]} />
            <meshStandardMaterial color={riskColor(p)} emissive={riskColor(p)} emissiveIntensity={0.35} roughness={0.4} /></mesh>
          <Html position={[x, y + 0.9, z]} center style={{ pointerEvents: 'none' }} zIndexRange={[6, 0]}>
            <div style={{ color: '#fff', fontSize: 11.5, whiteSpace: 'nowrap', textAlign: 'center', textShadow: '0 1px 3px #000' }}>
              <b>{Math.round(p * 100)}%</b><br /><span style={{ color: tied[i] ? '#E2E8F0' : '#A0AEC0' }}>{labels[i]}</span></div>
          </Html>
        </group>
      })}
      <gridHelper args={[16, 8, '#2A3E66', '#1F3158']} />
      <OrbitControls key={resetKey} enableDamping autoRotate={motion} autoRotateSpeed={0.6} minDistance={10} maxDistance={40} target={[0, 3.5, 0]} />
    </Canvas>
  )
}
