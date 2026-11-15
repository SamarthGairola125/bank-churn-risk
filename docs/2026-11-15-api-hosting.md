# Hosting the live-scoring API

The web app works fully **without** the API (static mode: every number comes from precomputed JSON).
Hosting the API adds **live mode**: the "Score a customer" section then calls the same Python model
(`models/churn_bundle.joblib`) for any inputs you type, plus live explanations and counterfactuals.
There is no model logic in JavaScript, so live mode and the notebooks always agree.

Endpoints: `GET /health`, `GET /version`, `POST /predict`, `POST /explain`, `POST /counterfactuals`
(interactive docs at `/docs` once deployed).

These deployments must be done from **your own** accounts; nothing here is deployed on your behalf.

## Option A — Render (Blueprint, recommended)

1. Push the repository to GitHub (the `models/` folder must be committed; it is 6.6 MB).
2. Render dashboard → **New → Blueprint** → choose the repo. Render reads `render.yaml`.
3. In the service's **Environment** tab set `CORS_ORIGINS` to your real site URLs, comma-separated,
   e.g. `https://churn-3d.netlify.app,https://churn-risk.streamlit.app`.
4. Wait for the build (~5–8 min, it installs the pinned `requirements.txt`), then open
   `https://<service>.onrender.com/health` → `{"status":"ok",...}`.
5. Free plan note: the service sleeps when idle; the first call after a sleep is slow (30–60 s).
   Say this in the video if you demo live mode.

## Option B — Hugging Face Spaces (Docker)

1. Create a Space → SDK **Docker** → blank.
2. Add the repo files the image needs: `requirements.txt`, `src/`, `api/`, `models/`, `data/`,
   `reports/results/`, and copy `api/Dockerfile` to the Space root as `Dockerfile`.
3. Put this header at the top of the Space's `README.md` (Spaces expect port 7860 unless told otherwise):

   ```yaml
   ---
   title: Churn Risk API
   sdk: docker
   app_port: 8000
   ---
   ```
4. In **Settings → Variables** add `CORS_ORIGINS` with your site URLs.
5. The API is then at `https://<user>-<space>.hf.space` (check `/health`).

## Option C — any Docker host / local

```bash
docker build -f api/Dockerfile -t churn-api .
docker run -p 8000:8000 -e CORS_ORIGINS="http://localhost:5173" churn-api
# or without Docker (this path was tested; the Docker image itself has not been built yet):
pip install -r requirements.txt && uvicorn api.main:app --port 8000
```

## Connect the web app to the API

Build the web app with the API address baked in, then redeploy `web/dist`:

```bash
cd web
VITE_API_URL="https://<service>.onrender.com" npm run build
```

On Netlify/Vercel set `VITE_API_URL` as a build environment variable instead. With it set, the Score
section shows a scoring form that calls the API; if the API is asleep or unreachable it shows a plain
error and keeps your inputs. Without it, the section links to the Streamlit app (`VITE_STREAMLIT_URL`)
and to the real scored customers in the galaxy.

## Check it works

```bash
curl https://<service>.onrender.com/health
curl -X POST https://<service>.onrender.com/predict -H "Content-Type: application/json" \
  -d '{"CreditScore":600,"Geography":"Germany","Gender":"Female","Age":52,"Tenure":1,"Balance":0,
       "NumOfProducts":1,"HasCrCard":1,"IsActiveMember":0,"EstimatedSalary":50000}'
```

Security notes: the API is read-only, stores nothing, and accepts only the ten customer fields
(validated by Pydantic ranges). Keep `CORS_ORIGINS` to your own sites rather than `*` in production.
