# Performance and accessibility audit — 3D web app

Date: 2026-11-15 · Build: `web/dist` (Vite 8, React 19, three.js 0.187) served locally · Raw numbers:
`docs/audits/2026-11-15-measurements.json` · Full reports: `docs/audits/2026-11-15-lighthouse-{desktop,mobile}.html`

**Read this first.** All measurements were taken in a headless Chrome on a 2-vCPU cloud machine with
**no GPU**: WebGL ran in software (SwiftShader). That is a *worst case* for the 3D scenes. Real-device frame
rates were **not** measured here; the table at the end is a short checklist to do that on your own laptop and
phone before recording the video.

## 1. Lighthouse 12

| Run | Performance | Accessibility | Best practices | SEO | FCP | LCP | TBT | CLS |
|---|---|---|---|---|---|---|---|---|
| Desktop (3D on) | **100** | **100** | **100** | **100** | 0.5 s | 0.6 s | 0 ms | 0 |
| Mobile, simulated 4G + 4× CPU (3D on) | **90** | **100** | **100** | **100** | 2.3 s | 2.6 s | 220 ms | 0 |
| Desktop, WebGL disabled (2D fallback) | 100 | 100 | 100 | 100 | 0.5 s | 0.5 s | 0 ms | 0 |
| Mobile, WebGL disabled (2D fallback) | 91 | 100 | 100 | 100 | 2.4 s | 2.7 s | 170 ms | 0 |

Honest caveat: the decorative 3D backdrop behind the hero starts after the page is idle (≈2.5 s, or at the
first click/scroll/key). Lighthouse finishes its load measurement before that, so the scores above describe
the *loading* experience; the cost of running the 3D afterwards is covered by the frame-rate section.

### What the first run found, and what was fixed

The first audit of this build scored **Performance 32 (desktop) / 13 (mobile)**, CLS 0.34 / 0.61, and
mobile Accessibility 96. Fixes, all kept in the code:

1. **Off-screen 3D scenes were still rendering.** The visibility hook read its element before the element
   existed and fell back to "visible", so every scene loaded and animated from the start. It now uses a
   callback ref and pauses scenes that are off screen (`web/src/lib/useInView.ts`). This alone roughly
   doubled the measured frame rate of the scene on screen.
2. **Large data loaded up front.** `galaxy.json` (1.85 MB) and `terrain.json` now download only when their
   section is within ~900 px of the screen; the hero fetches its copy after idle.
3. **Layout shift.** The footer used to jump when results arrived; the loading state now reserves the height.
4. **3D never mounts when it is not wanted** (no WebGL, or 2D mode chosen before scrolling there).
5. **Mobile header** wrapped its buttons over the page; it now reflows on narrow screens.
6. Hero copy no longer fades in, so the largest text paints immediately.

## 2. Frame rates (software WebGL, worst case)

6-second samples with `requestAnimationFrame`, motion on, scene centred on screen.

| Scene | Desktop 1440×900 fps (p95 frame) | Mobile viewport 390×844 fps (p95 frame) |
|---|---|---|
| Hero galaxy backdrop | 22.9 (50 ms) | 28.5 (50 ms) |
| Record Galaxy / Constellations (4,000 points) | 21.8 (67 ms) | 34.9 (33 ms) |
| Model Ensemble Orbit | 11.2 (100 ms) | 60.1 (17 ms) |
| Risk Terrain | 17.3 (83 ms) | 37.1 (33 ms) |
| No scene on screen (all paused) | 60.3 (17 ms) | 60.3 (17 ms) |

JS heap after visiting every scene: ~17 MB. The "all paused" row shows scenes stop costing anything once
scrolled away. With any real GPU these scenes are light (≤ 4,000 points, a 61×61 surface, 6 spheres); if a
device struggles, **Motion off** stops auto-rotation and **2D mode** replaces every scene with an exact
2D chart.

## 3. Accessibility audit (axe-core 4, WCAG 2.0/2.1/2.2 A + AA, plus best practice)

| State | Rules passed | Violations | Needs manual review |
|---|---|---|---|
| Light theme, every section loaded | 49 | **0** | colour contrast over gradients/canvas |
| Dark theme | 49 | **0** | same |
| 2D mode | 49 | **0** | same |
| Command palette open | 53 | **0** | same |
| Mobile 390 px | 45 | **0** | same |

Fixed during the audit: badge colours too dark in the dark theme (13 nodes), muted list text with a fixed
light-theme colour, palette hint text on the amber highlight, the ⌘K button's accessible name not matching
its visible text, and `aria-label` on elements without a role (KPI group, 3D canvases now `role="img"`).

**Manual review of the items axe cannot compute** (text over gradients). Worst-case pairs, WCAG ratio:

| Text | Background | Ratio | AA (4.5:1) |
|---|---|---|---|
| White | navy `#0F1E3D` | 16.5 | pass |
| Light grey `#CBD5E0` | navy | 11.1 | pass |
| Secondary grey `#A0AEC0` | navy panel `#16294F` | 6.4 | pass |
| Amber `#E0A100` | navy | 7.3 | pass |
| Navy on amber (active buttons) | `#E0A100` | 7.3 | pass |
| Muted `#4A5568` | paper `#F7F8FA` | 7.1 | pass |
| Kicker amber-text `#8A6100` | white | 5.5 | pass |
| Dark theme muted `#A9B6CA` | `#0B1424` | 9.0 | pass |

**Keyboard.** First Tab lands on "Skip to content"; 39 distinct controls reachable in sequence; visible
amber focus ring everywhere; `Ctrl/⌘ K` opens the palette (↑/↓, Enter, Esc); presentation mode uses ←/→,
Space, PageUp/PageDown, Esc. Every 3D scene has an exact 2D equivalent, a text summary and does not
require a pointer to read results. `prefers-reduced-motion` is honoured.

Not covered by automated tools (do before calling it "WCAG-conformant"): a screen-reader pass
(NVDA or VoiceOver) through the Story and Score sections, and 200 % browser zoom.

## 4. Real-device checklist (5 minutes, before recording)

1. Open the deployed site in Chrome on your laptop → DevTools → **Rendering → Frame rendering stats**.
   Scroll to each 3D scene and note the fps.
2. On your phone, open the site, rotate the galaxy, switch Personas on and off, and check it stays smooth.
3. Optional: DevTools → Lighthouse → Mobile → Analyze; compare with the table above.

Write your numbers here: laptop ____ fps · phone ____ fps.

## Re-run

```bash
cd web && npm run build && (cd dist && python -m http.server 8710) &
npx lighthouse http://localhost:8710/ --preset=desktop --view
python scripts/audit_axe.py   # needs `npm i axe-core` in the working folder and playwright
python scripts/audit_fps.py
```
