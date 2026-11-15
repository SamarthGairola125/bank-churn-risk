import { useCallback, useEffect, useState } from 'react'
// Pause 3D rendering when a scene is scrolled out of view (saves GPU and battery).
export function useInView<T extends Element>(margin = '200px') {
  // Callback ref: the observer attaches whenever the element actually mounts (it may appear only
  // after its data loads), instead of assuming "visible" when the ref is still empty.
  const [el, setEl] = useState<T | null>(null)
  const ref = useCallback((node: T | null) => setEl(node), [])
  const [inView, set] = useState(false)
  const [seen, setSeen] = useState(false)
  useEffect(() => {
    if (!el) return
    if (typeof IntersectionObserver === 'undefined') { set(true); setSeen(true); return }
    const io = new IntersectionObserver(([e]) => { set(e.isIntersecting); if (e.isIntersecting) setSeen(true) }, { rootMargin: margin })
    io.observe(el)
    return () => io.disconnect()
  }, [el, margin])
  return { ref, inView, seen }
}

// Latches true: once a 3D scene has been mounted it stays mounted (hidden when 2D mode is on),
// because unmounting a canvas with HTML labels throws in drei. Never mounts if 3D is never wanted.
export function useEverTrue(v: boolean) {
  const [ever, set] = useState(v)
  useEffect(() => { if (v && !ever) set(true) }, [v, ever])
  return ever || v
}
