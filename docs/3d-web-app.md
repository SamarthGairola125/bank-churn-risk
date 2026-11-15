# 3D Web App: Design, Scenes and Verification

**What it is:** an additional showcase front end (`web/`) for the same frozen model. The required Streamlit app is unchanged in role and remains the primary deliverable.

## Architecture (one inference core, many front ends)
```
src/ + models/churn_bundle.joblib  (frozen EBM v1, sha256 5f931a5d26423a11)
 ├── notebooks/                 analysis
 ├── app/streamlit_app.py       required app (live scoring)
 ├── api/main.py                FastAPI: /predict /explain /counterfactuals (live mode)
 └── scripts/build_web_artifacts.py → web/public/data/*.json → web/ (React + Vite + React Three Fiber)
```
- **Client-side inference strategy:** none in JavaScript (feature logic is never duplicated). *Static mode* reads precomputed real model outputs. *Live mode* calls the API (Strategy A) when built with `VITE_API_URL`.
- **Parity verified** for reference customers: notebook = core = API = Streamlit = web (via API). The test is `tests/test_api.py`; a browser check showed 92% everywhere for the default profile.

## Design system: "Institutional Calm"
Deep navy `#0F1E3D`, paper `#F7F8FA`, amber `#E0A100` (amber text `#8A6100`). The risk scale runs steel blue → amber → crimson, so it changes in lightness as well as hue. Numbers use tabular figures. A four-badge honesty system appears everywhere: **Observed · Model estimate · Your assumption · Simulated**.

## Scenes (each has an exact 2D alternative and a fallback)
| Scene | Data | 2D alternative | Notes |
|---|---|---|---|
| Record Galaxy (also the hero) | 4,000 held-out customers; PCA fitted on the 6,000 training rows; colour = model risk / persona / actual outcome | PC1 × PC2 scatter (same colours, clickable) | Click → exact EBM drivers. PCA distances are a profile summary, not a risk measure (stated on screen). No names or IDs exported |
| Archetype Constellations (Galaxy "Personas" layout) | Same 4,000 customers; persona assigned in Python by the saved k-means persona model; below-threshold customers grouped separately | One dot-row per persona, sorted by risk | Animated morph from PCA; labels show n, mean predicted and observed churn. Personas describe cluster averages, not individuals |
| Model Ensemble Orbit | Each held-out customer's probability from the six trained models (`m` in `galaxy.json`) | Dot strip of six probabilities with the threshold line (always shown beside the scene) | Larger spheres = the four statistically tied models; spread ≥ 15 points flags "prefer human review" |
| Risk Terrain + threshold plane | Frozen-model predictions on an age × balance grid for 36 profiles (other inputs at training medians) | Heatmap with threshold cells outlined | Threshold slider is analysis-only; deployed default stays 29.5% |

**Never in 3D:** exact comparisons. All bars, intervals and metrics are 2D SVG with zero baselines, sample sizes and CIs.

## Accessibility and motion
- Respects `prefers-reduced-motion`; a manual **Motion** toggle stops auto-rotation and number tweens.
- **2D mode** toggle; forced automatically when WebGL is unavailable.
- Every SVG chart has a `<title>`/aria-label; keyboard focus ring in amber; skip link.
- Off-screen scenes pause rendering (IntersectionObserver → `frameloop="never"`); scenes are wrapped in an error boundary.
- Dark/light theme (CSS variables, `prefers-color-scheme`, saved in localStorage when allowed); command palette `Ctrl/⌘ K`; presentation mode `P` / ← → / Esc.
- Shareable views: `sel`, `color`, `layout`, `tg`, `tgen`, `ta`, `tp`, `thr` in the query string (view settings only — no personal data).
- Formal audit (Lighthouse, axe-core, frame rates): [`2026-11-15-performance-and-accessibility-audit.md`](2026-11-15-performance-and-accessibility-audit.md).

## Measured (local build, 2026-11-15)
| Asset | gzip |
|---|---|
| Landing JS (React + app) | ~88 KB |
| three.js + R3F chunk (lazy, loaded only for 3D) | ~250 KB |
| CSS | ~4 KB |
| Data: summary / terrain / galaxy JSON (raw; galaxy and terrain load only near their sections) | 32 KB / 242 KB / 1.8 MB |

Lighthouse: desktop 100/100/100/100, simulated mobile 90/100/100/100. axe-core: 0 violations. Frame rates were measured only with software WebGL on a GPU-less machine (worst case, 11–35 fps per scene; 60 fps when scenes are paused). Real-device fps are not yet measured — checklist in the audit doc.

## Run / deploy
```bash
python -m scripts.build_web_artifacts          # regenerate data from the frozen model
cd web && npm install && npm run dev           # local dev on http://localhost:5173
npm run build                                  # static site in web/dist (any static host)
# optional live scoring:
uvicorn api.main:app --port 8000               # then build with VITE_API_URL=http://localhost:8000
```
Static hosting: Netlify / Vercel / Cloudflare Pages (root `web`, build `npm run build`, output `dist`) or GitHub Pages. Set `VITE_STREAMLIT_URL` to link the Score section to your deployed Streamlit app.
