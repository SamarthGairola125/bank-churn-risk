import { useState } from 'react'
import { copyText, scenarioUrl, useScenario } from '../lib/store'

export default function CopyLink({ label = 'Copy link to this view' }: { label?: string }) {
  const { s } = useScenario()
  const [state, set] = useState<'' | 'ok' | 'show'>('')
  const url = scenarioUrl(s)
  return <span style={{ display: 'inline-flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
    <button className="tgl" onClick={async () => set((await copyText(url)) ? 'ok' : 'show')}>{state === 'ok' ? '✓ Link copied' : `🔗 ${label}`}</button>
    {state === 'show' && <input aria-label="Link to this view" readOnly value={url} onFocus={(e) => e.target.select()} style={{ width: 220, fontSize: 11 }} />}
  </span>
}
