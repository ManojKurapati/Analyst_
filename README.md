# DataPilot — AI Analysis Dashboard

DataPilot is an AI-powered data analysis dashboard. Users upload a CSV, XLSX, or JSON
file (or paste a public URL), and a pipeline of five specialised Claude sub-agents
profiles, plans, builds, analyses, and explains the data — producing a fully
interactive, shareable dashboard.

| Agent | Role |
|---|---|
| Cleaner | Profiles columns and surfaces data quality issues |
| Planner | Chooses which charts to build |
| Builder | Shapes raw rows into Recharts-ready data |
| ML Analyst | Runs regression, clustering, anomaly detection, correlation |
| Explainer | Writes plain-English insights for every ML result |

**Stack:** FastAPI · Python 3.12 · pandas · scikit-learn · Anthropic SDK · PostgreSQL ·
React 18 + Vite · Tailwind · Recharts · Render.

See [CLAUDE.md](CLAUDE.md) for the full architectural specification.

---

## Environment variables

Copy `.env.example` to `.env` and fill in the values below. Never commit `.env`.

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | yes | — | Anthropic API key (server-side only) |
| `DATABASE_URL` | yes | — | `postgresql+asyncpg://user:pass@host:5432/datapilot` |
| `JWT_SECRET` | yes | — | Generate with `openssl rand -base64 32` |
| `JWT_ALGORITHM` | no | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | `10080` | Token lifetime in minutes (7 days) |
| `GOOGLE_CLIENT_ID` | no | — | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | no | — | Google OAuth client secret |
| `REDIS_URL` | no | `redis://localhost:6379` | Redis URL for ARQ background jobs |
| `ENVIRONMENT` | no | `development` | `development` or `production` |
| `ALLOWED_ORIGINS` | no | `http://localhost:5173` | Comma-separated CORS origins |
| `MAX_FILE_SIZE_MB` | no | `10` | Upload size cap |
| `MAX_ROWS` | no | `100000` | Row count cap per dataset |

Frontend env (`frontend/.env.local`):

| Variable | Required | Default | Description |
|---|---|---|---|
| `VITE_API_URL` | yes | `http://localhost:8000` | Backend base URL |

---

## Local development

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# Start local Postgres
docker run --name datapilot-db \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=datapilot \
  -p 5432:5432 -d postgres

# Copy and fill env
cp ../.env.example .env
# Set ANTHROPIC_API_KEY and
# DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/datapilot

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
# Set VITE_API_URL=http://localhost:8000 in frontend/.env.local
npm run dev
# → http://localhost:5173
```

---

## Testing

```bash
cd backend
pytest tests/ -v --asyncio-mode=auto
```

Test suites:

| File | Covers |
|---|---|
| `tests/test_parsers.py` | CSV/XLSX/JSON parsing edge cases |
| `tests/test_ml.py` | regression, clustering, anomaly, correlation outputs |
| `tests/test_agents.py` | mocks the Anthropic SDK, verifies JSON parsing |
| `tests/test_routes.py` | full API routes via `httpx.AsyncClient` with mocked agents |

Tests never require `ANTHROPIC_API_KEY` — the SDK is mocked end-to-end.

---

## Deployment (Render)

Deployment uses Render's Infrastructure-as-Code (`render.yaml` at the repo root)
to provision the backend Web Service, the frontend Static Site, and the managed
PostgreSQL database in one shot.

### 1. Generate `requirements.txt` from `pyproject.toml`

Render's Python runtime installs from `requirements.txt`. Re-export whenever
backend dependencies change:

```bash
pip install uv
uv export --no-hashes > backend/requirements.txt
```

Commit the regenerated file.

### 2. Deploy

```bash
# Install Render CLI
npm i -g @render-com/cli

# Login
render login

# Deploy (picks up render.yaml automatically)
render deploy
```

### 3. Set the Anthropic secret in the dashboard

`ANTHROPIC_API_KEY` is declared with `sync: false`, so Render will not pull it
from the repo. Set it manually:

> Render dashboard → `datapilot-backend` → **Environment** → add
> `ANTHROPIC_API_KEY = <your key>`

`JWT_SECRET` is `generateValue: true` and is created automatically on first
deploy.

### 4. Run migrations (one-time)

```bash
render ssh datapilot-backend
alembic upgrade head
```

The frontend will be served at `https://datapilot-frontend.onrender.com` and
the backend at `https://datapilot-backend.onrender.com`. Health check:

```bash
curl https://datapilot-backend.onrender.com/health
# → {"status":"ok"}
```

---

## Deployment checklist

See [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md) — maps each item in the
spec's Definition of Done to a verifiable action.

---

## Repository layout

See [CLAUDE.md §3](CLAUDE.md) for the full tree. Top level:

```
datapilot/
├── CLAUDE.md            ← architectural spec — read before changing anything
├── README.md            ← you are here
├── render.yaml          ← Render IaC
├── .env.example
├── backend/             ← FastAPI app + agent pipeline + ML + tests
└── frontend/            ← React + Vite + Tailwind dashboard
```
