import { useEffect, useMemo, useRef, useState } from 'react'

export type Cmd = { id: string; label: string; hint?: string; run: () => void }

// Ctrl/Cmd+K command palette: type to filter, ↑/↓ to move, Enter to run, Esc to close.
export default function Palette({ open, onClose, commands }: { open: boolean; onClose: () => void; commands: Cmd[] }) {
  const [q, setQ] = useState(''), [i, setI] = useState(0)
  const input = useRef<HTMLInputElement>(null)
  const list = useMemo(() => commands.filter((c) => (c.label + ' ' + (c.hint || '')).toLowerCase().includes(q.toLowerCase())), [q, commands])
  useEffect(() => { if (open) { setQ(''); setI(0); setTimeout(() => input.current?.focus(), 0) } }, [open])
  useEffect(() => setI(0), [q])
  if (!open) return null
  const run = (c?: Cmd) => { if (!c) return; onClose(); c.run() }
  return <div className="pal-bg" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose() }}>
    <div className="pal" role="dialog" aria-modal="true" aria-label="Command palette">
      <input ref={input} value={q} onChange={(e) => setQ(e.target.value)} placeholder="Jump to a section or run a command…" aria-label="Search commands"
        role="combobox" aria-expanded="true" aria-controls="pal-list" aria-activedescendant={list[i] ? `pal-${list[i].id}` : undefined}
        onKeyDown={(e) => {
          if (e.key === 'ArrowDown') { e.preventDefault(); setI((x) => Math.min(list.length - 1, x + 1)) }
          else if (e.key === 'ArrowUp') { e.preventDefault(); setI((x) => Math.max(0, x - 1)) }
          else if (e.key === 'Enter') { e.preventDefault(); run(list[i]) }
          else if (e.key === 'Escape') { e.preventDefault(); onClose() }
        }} />
      <ul id="pal-list" role="listbox" aria-label="Commands">
        {list.map((c, k) => <li key={c.id} id={`pal-${c.id}`} role="option" aria-selected={k === i} onMouseEnter={() => setI(k)} onClick={() => run(c)}>
          <span>{c.label}</span>{c.hint && <small>{c.hint}</small>}</li>)}
        {!list.length && <li aria-disabled="true">No matching command</li>}
      </ul>
      <div className="hint"><kbd>↑</kbd> <kbd>↓</kbd> move · <kbd>Enter</kbd> run · <kbd>Esc</kbd> close</div>
    </div>
  </div>
}
