# Deployment Checklist

Maps each item in [CLAUDE.md §22 — Definition of Done](CLAUDE.md) to a
verifiable action. Tick each box only after the verification command or step
returns the expected result.

---

## Functional behaviour

- [ ] **User can drag-and-drop CSV, XLSX, JSON**
  Verify: open the deployed frontend → drop a sample of each type → analysis
  starts and chart cards render. Edge: rejected file type shows an error
  toast, not a crash.

- [ ] **User can paste a URL to a public CSV**
  Verify: paste a known-good public CSV URL in the URL field → pipeline
  completes. Server fetch timeout is 30 s; URL must be reachable from
  Render's egress.

- [ ] **ProgressStepper shows all 5 agents updating live**
  Verify: during a run, the stepper transitions each of
  `cleaner → planner+ml → builder → explainer` from `running` to `done`
  in real time. Confirm `X-Accel-Buffering: no` is being honoured (no batched
  updates at the end).

- [ ] **Dashboard renders ≥ 6 charts for a typical dataset**
  Verify: upload a dataset with ≥ 4 continuous + 1 categorical column. The
  Planner cap is 10; the floor is 6 for "typical" inputs.

- [ ] **ML panel shows correlation, clustering, anomaly, regression**
  Verify: same dataset → all four ML result cards present.
  `select_techniques` requires ≥ 2 continuous cols (3 for anomaly).

- [ ] **Each ML result has a plain-English Insight card**
  Verify: insight count equals ML result count. Headlines are concrete (lead
  with a number or column name) — no "the analysis revealed patterns"
  filler.

- [ ] **Analysis history persists to PostgreSQL**
  Verify:
  ```bash
  render ssh datapilot-backend
  psql $DATABASE_URL -c "SELECT id, filename, row_count, created_at FROM analyses ORDER BY created_at DESC LIMIT 5;"
  ```
  A row exists for the most recent run.

---

## Infrastructure

- [ ] **Backend deployed on Render Web Service**
  Verify: `render services list` shows `datapilot-backend` with status
  `live`. Render dashboard shows the latest commit SHA.

- [ ] **Frontend deployed on Render Static Site**
  Verify: `render services list` shows `datapilot-frontend` with status
  `live`. Visit `https://datapilot-frontend.onrender.com` — index loads.

- [ ] **`/health` endpoint returns `{"status": "ok"}`**
  Verify:
  ```bash
  curl https://datapilot-backend.onrender.com/health
  # → {"status":"ok"}
  ```
  Render's health check is wired to this path (`healthCheckPath: /health`
  in `render.yaml`).

---

## Code quality

- [ ] **`mypy backend/app --strict` passes**
  Verify:
  ```bash
  cd backend
  mypy app --strict
  # → Success: no issues found in N source files
  ```
  Run in CI on every PR, not just at release.

- [ ] **`pytest tests/ -v --asyncio-mode=auto` passes**
  Verify all four test suites green:
  ```bash
  cd backend
  pytest tests/ -v --asyncio-mode=auto
  ```
  No `ANTHROPIC_API_KEY` should be required — the SDK is mocked end-to-end.

---

## Security

- [ ] **No secrets in git**
  Verify:
  ```bash
  git log --all --full-history -- "*.env" "*.env.*" "*secret*"
  # → empty
  git grep -nE "sk-ant-|AIza|password\s*=\s*[\"'][^\"']" -- ':!*.md'
  # → empty
  ```
  `ANTHROPIC_API_KEY` is `sync: false` in `render.yaml` (set manually);
  `JWT_SECRET` is `generateValue: true`.

- [ ] **CORS locked to production origin**
  Verify in Render dashboard: `ALLOWED_ORIGINS` =
  `https://datapilot-frontend.onrender.com`. Confirm a cross-origin POST from
  another domain is blocked (browser DevTools → Network → CORS error).

- [ ] **Security headers present**
  Verify:
  ```bash
  curl -I https://datapilot-backend.onrender.com/health | \
    grep -iE "x-content-type-options|x-frame-options|referrer-policy"
  ```
  All three headers should appear.

- [ ] **Upload limits enforced**
  Verify: upload a 15 MB CSV → 413 response. Upload a file with > 100k rows
  → 413 response.

---

## Performance

- [ ] **Lighthouse ≥ 80 desktop**
  Verify: Chrome DevTools → Lighthouse → Desktop → Performance score ≥ 80
  on the dashboard route after a completed analysis.

---

## Pre-deploy ritual

Run this before each `render deploy`:

```bash
# 1. Regenerate requirements.txt from pyproject.toml
cd backend
uv export --no-hashes > requirements.txt
git diff requirements.txt   # sanity check

# 2. Run the test suite locally
pytest tests/ -v --asyncio-mode=auto

# 3. Type check
mypy app --strict

# 4. Build the frontend locally to catch errors early
cd ../frontend
npm ci && npm run build

# 5. Commit and deploy
cd ..
git add -A && git commit -m "Deploy <summary>"
git push
render deploy
```

## Post-deploy smoke test

```bash
# Backend healthy
curl https://datapilot-backend.onrender.com/health

# Frontend loads
curl -I https://datapilot-frontend.onrender.com | head -1

# Full pipeline (small public CSV)
curl -X POST https://datapilot-backend.onrender.com/api/analyse \
  -F "url=https://raw.githubusercontent.com/datasets/iris/master/data/iris.csv" \
  --no-buffer | head -50
```
