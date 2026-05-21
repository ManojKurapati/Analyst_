# CLAUDE.md — DataPilot AI Analysis Dashboard (Python Stack)

> **Production-grade, deployable specification for Claude Code.**
> Read this entire file before writing a single line of code.
> Every architectural decision, agent prompt, and deployment step is defined here.

---

## 1. Project Overview

**DataPilot** is an AI-powered data analysis dashboard.

- User uploads a CSV, XLSX, or JSON file — or pastes a URL pointing to one
- A pipeline of five specialised Claude sub-agents processes it:
  1. **Cleaner** — profiles and cleans the dataset
  2. **Planner** — decides which visualisations to build
  3. **Builder** — transforms data into chart-ready format
  4. **ML Analyst** — runs regression, clustering, anomaly detection, correlation
  5. **Explainer** — writes plain-English insights for every ML result
- Output: a fully interactive, shareable analysis dashboard

**Architecture:** Python (FastAPI) backend + React (Vite) frontend, deployed as two services on Render.

---

## 2. Tech Stack

| Layer | Choice |
|---|---|
| Backend framework | **FastAPI** (async, streaming-native) |
| Language | **Python 3.12** |
| ASGI server | **Uvicorn** + **Gunicorn** (production) |
| Data parsing | **pandas** (CSV/XLSX/JSON), **openpyxl** (XLSX engine) |
| ML | **scikit-learn** (regression, k-means, isolation forest), **scipy** (correlation) |
| Claude SDK | **anthropic** (official Python SDK, `>=0.40.0`) |
| Validation | **pydantic v2** (all request/response models) |
| Settings | **pydantic-settings** (env var management) |
| Database | **SQLAlchemy 2.0** async + **asyncpg** + **PostgreSQL** (Render managed) |
| Migrations | **Alembic** |
| File uploads | **python-multipart** |
| Auth | **FastAPI-Users** with JWT (email/password + Google OAuth) |
| Background tasks | **FastAPI BackgroundTasks** (light) / **ARQ** with Redis (heavy async jobs) |
| Frontend | **React 18 + Vite** |
| Frontend styling | **Tailwind CSS v3** |
| Charts | **Recharts** |
| State | **Zustand** |
| HTTP client | **axios** |
| Deployment | **Render** (backend as Web Service, frontend as Static Site) |
| Secrets | Render Environment Variables — never committed |

---

## 3. Repository Structure

```
datapilot/
├── CLAUDE.md
├── .env.example                    ← committed (no secrets)
├── .gitignore
├── render.yaml                     ← Render IaC config
├── backend/
│   ├── pyproject.toml              ← dependencies (uv / pip)
│   ├── alembic.ini
│   ├── alembic/
│   │   └── versions/
│   ├── Procfile                    ← for Render: web + worker processes
│   └── app/
│       ├── main.py                 ← FastAPI app factory
│       ├── config.py               ← pydantic-settings
│       ├── database.py             ← async SQLAlchemy engine + session
│       ├── models.py               ← ORM models
│       ├── schemas.py              ← all Pydantic v2 schemas (shared types)
│       ├── routers/
│       │   ├── analyse.py          ← POST /api/analyse (SSE streaming)
│       │   ├── upload.py           ← POST /api/upload
│       │   ├── history.py          ← GET /api/history
│       │   └── auth.py             ← auth routes
│       ├── agents/
│       │   ├── client.py           ← Anthropic SDK singleton
│       │   ├── orchestrator.py     ← pipeline fan-out logic
│       │   ├── cleaner.py          ← Agent 1
│       │   ├── planner.py          ← Agent 2
│       │   ├── builder.py          ← Agent 3
│       │   ├── ml_analyst.py       ← Agent 4
│       │   └── explainer.py        ← Agent 5
│       ├── ml/
│       │   ├── regression.py
│       │   ├── clustering.py
│       │   ├── anomaly.py
│       │   └── correlation.py
│       ├── parsers/
│       │   ├── csv_parser.py
│       │   ├── xlsx_parser.py
│       │   └── json_parser.py
│       └── middleware/
│           ├── cors.py
│           ├── rate_limit.py
│           └── security_headers.py
└── frontend/
    ├── package.json
    ├── vite.config.ts
    ├── tailwind.config.ts
    ├── tsconfig.json
    ├── index.html
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── api/
        │   └── client.ts           ← axios instance + SSE hook
        ├── store/
        │   └── analysisStore.ts    ← Zustand
        ├── components/
        │   ├── upload/
        │   │   ├── DropZone.tsx
        │   │   └── UrlInput.tsx
        │   └── dashboard/
        │       ├── DashboardShell.tsx
        │       ├── ProgressStepper.tsx
        │       ├── ChartGrid.tsx
        │       ├── ChartCard.tsx
        │       ├── MLPanel.tsx
        │       └── InsightsPanel.tsx
        └── types/
            └── index.ts            ← mirrors backend Pydantic schemas
```

---

## 4. Environment Variables

### `.env.example` (commit this file, never `.env`)
```bash
# Anthropic
ANTHROPIC_API_KEY=your_key_here

# Database (Render provides this automatically)
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/datapilot

# Auth
JWT_SECRET=generate_with_openssl_rand_base64_32
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# Google OAuth (optional)
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=

# Redis (for ARQ background jobs, Render Redis add-on)
REDIS_URL=redis://localhost:6379

# App
ENVIRONMENT=development          # development | production
ALLOWED_ORIGINS=http://localhost:5173
MAX_FILE_SIZE_MB=10
MAX_ROWS=100000
```

### `backend/app/config.py`
```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str
    database_url: str
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080
    redis_url: str = "redis://localhost:6379"
    environment: str = "development"
    allowed_origins: list[str] = ["http://localhost:5173"]
    max_file_size_mb: int = 10
    max_rows: int = 100_000

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

---

## 5. FastAPI App Factory (`backend/app/main.py`)

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import engine, Base
from app.routers import analyse, upload, history, auth

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables if not exist (migrations handle production)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="DataPilot API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if not settings.is_production else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(analyse.router, prefix="/api", tags=["analyse"])
app.include_router(history.router, prefix="/api", tags=["history"])


@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

---

## 6. Pydantic Schemas — Single Source of Truth (`backend/app/schemas.py`)

All types are defined here. Frontend TypeScript types must mirror these exactly.

```python
from __future__ import annotations
from typing import Literal, Optional, Any
from pydantic import BaseModel, Field
from enum import Enum


# ── Column / Dataset ────────────────────────────────────────────────────────

class ColumnType(str, Enum):
    continuous = "continuous"
    categorical = "categorical"
    datetime = "datetime"
    id = "id"
    text = "text"


class ColumnMeta(BaseModel):
    name: str
    type: ColumnType
    null_count: int
    unique_count: int
    sample_values: list[str | float | int]
    min: Optional[float] = None
    max: Optional[float] = None
    mean: Optional[float] = None
    std_dev: Optional[float] = None


class DatasetMeta(BaseModel):
    row_count: int
    column_count: int
    columns: list[ColumnMeta]
    sample: list[dict[str, Any]]        # first 20 rows
    issues: list[str] = Field(default_factory=list)


# ── Viz Plan ────────────────────────────────────────────────────────────────

class ChartType(str, Enum):
    bar = "bar"
    line = "line"
    scatter = "scatter"
    histogram = "histogram"
    pie = "pie"
    heatmap = "heatmap"
    boxplot = "boxplot"
    area = "area"


class VizPlanItem(BaseModel):
    id: str
    chart_type: ChartType
    title: str
    x_col: str
    y_col: Optional[str] = None
    color_col: Optional[str] = None
    rationale: str
    priority: int


class VizPlan(BaseModel):
    items: list[VizPlanItem]


# ── Built Chart ─────────────────────────────────────────────────────────────

class RechartsConfig(BaseModel):
    chart_component: ChartType
    x_data_key: str
    y_data_key: Optional[str] = None
    color_data_key: Optional[str] = None
    colors: list[str]
    x_label: str
    y_label: Optional[str] = None


class BuiltChart(BaseModel):
    id: str
    plan_item: VizPlanItem
    data: list[dict[str, Any]]
    recharts_config: RechartsConfig


# ── ML Results ──────────────────────────────────────────────────────────────

class RegressionResult(BaseModel):
    type: Literal["regression"] = "regression"
    target_column: str
    predictors: list[str]
    r2: float
    coefficients: dict[str, float]
    rmse: float


class ClusterResult(BaseModel):
    type: Literal["clustering"] = "clustering"
    k: int
    labels: list[int]
    inertia: float
    silhouette_score: float


class AnomalyResult(BaseModel):
    type: Literal["anomaly"] = "anomaly"
    anomaly_indices: list[int]
    scores: list[float]
    threshold: float
    anomaly_count: int


class CorrelationResult(BaseModel):
    type: Literal["correlation"] = "correlation"
    matrix: dict[str, dict[str, float]]
    top_pairs: list[dict[str, Any]]     # [{col_a, col_b, r}]


MLResult = RegressionResult | ClusterResult | AnomalyResult | CorrelationResult


# ── Insights ────────────────────────────────────────────────────────────────

class InsightSeverity(str, Enum):
    info = "info"
    warning = "warning"
    finding = "finding"


class Insight(BaseModel):
    ml_result_type: str
    headline: str
    explanation: str
    recommendation: Optional[str] = None
    severity: InsightSeverity


# ── Pipeline State (SSE events) ─────────────────────────────────────────────

class AgentStatus(str, Enum):
    idle = "idle"
    running = "running"
    done = "done"
    error = "error"


class AgentStatuses(BaseModel):
    cleaner: AgentStatus = AgentStatus.idle
    planner: AgentStatus = AgentStatus.idle
    builder: AgentStatus = AgentStatus.idle
    ml: AgentStatus = AgentStatus.idle
    explainer: AgentStatus = AgentStatus.idle


class PipelineEvent(BaseModel):
    event: str          # "progress" | "complete" | "error"
    payload: dict[str, Any]
```

---

## 7. Anthropic SDK Client (`backend/app/agents/client.py`)

```python
import anthropic
from app.config import get_settings
from functools import lru_cache

# Current production models
OPUS_MODEL = "claude-opus-4-7-20260416"    # complex tasks: planning, explaining
HAIKU_MODEL = "claude-haiku-4-5-20251001"  # fast tasks: cleaning, building


@lru_cache
def get_anthropic_client() -> anthropic.AsyncAnthropic:
    """Singleton async client — never instantiate per-request."""
    settings = get_settings()
    return anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
```

### JSON output helper (used by all agents)

```python
import json
import re
from typing import TypeVar, Type
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


async def call_agent_for_json(
    system_prompt: str,
    user_message: str,
    response_model: Type[T],
    model: str = HAIKU_MODEL,
    max_tokens: int = 4096,
) -> T:
    """
    Call Claude and parse the response as a Pydantic model.
    Retries once on JSON parse failure with an error hint.
    """
    client = get_anthropic_client()

    full_system = (
        system_prompt
        + "\n\nCRITICAL: Respond with valid JSON only. "
        "No markdown fences, no preamble, no text outside the JSON."
    )

    for attempt in range(3):
        response = await client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=full_system,
            messages=[{"role": "user", "content": user_message}],
        )

        raw = "".join(
            block.text for block in response.content if block.type == "text"
        )
        # Strip any accidental markdown fences
        raw = re.sub(r"```(?:json)?\n?", "", raw).strip()

        try:
            data = json.loads(raw)
            return response_model.model_validate(data)
        except (json.JSONDecodeError, Exception) as e:
            if attempt == 2:
                raise ValueError(f"Agent failed to return valid JSON after 3 attempts: {e}\nRaw: {raw[:500]}")
            # Hint on retry
            full_system += f"\n\nYour previous response caused this error: {e}. Fix it."
```

---

## 8. The Five Agents

### Agent 1 — Data Cleaner (`backend/app/agents/cleaner.py`)

**Model:** `HAIKU_MODEL` | **Input:** raw dataframe sample | **Output:** `DatasetMeta`

```python
import pandas as pd
import numpy as np
import json
from app.agents.client import call_agent_for_json, HAIKU_MODEL
from app.schemas import DatasetMeta, ColumnMeta, ColumnType

CLEANER_SYSTEM = """
You are a data quality analyst. Given column statistics and a sample, classify each column and identify issues.

Column type rules:
- "id": >95% unique, used as identifier — exclude from visualisations
- "continuous": numeric, >10 unique values
- "categorical": string or numeric with ≤20 unique values
- "datetime": contains ISO dates, epoch timestamps, or recognisable date strings
- "text": string columns with mean length >50 characters

Return a JSON object matching exactly:
{
  "row_count": int,
  "column_count": int,
  "columns": [
    {
      "name": str,
      "type": "continuous|categorical|datetime|id|text",
      "null_count": int,
      "unique_count": int,
      "sample_values": [up to 5 values],
      "min": float or null,
      "max": float or null,
      "mean": float or null,
      "std_dev": float or null
    }
  ],
  "sample": [first 5 rows as objects],
  "issues": ["list of data quality issues found"]
}
"""


async def run_cleaner(df: pd.DataFrame) -> DatasetMeta:
    """Profile the dataframe — compute stats locally, send only summary to Claude."""

    # Compute stats locally (never send full data to Claude)
    column_stats = []
    for col in df.columns:
        series = df[col]
        numeric = pd.to_numeric(series, errors="coerce")
        is_numeric = numeric.notna().sum() > len(series) * 0.8

        stat = {
            "name": col,
            "null_count": int(series.isna().sum()),
            "unique_count": int(series.nunique()),
            "sample_values": series.dropna().head(5).tolist(),
        }
        if is_numeric:
            stat.update({
                "min": float(numeric.min()) if not np.isnan(numeric.min()) else None,
                "max": float(numeric.max()) if not np.isnan(numeric.max()) else None,
                "mean": float(numeric.mean()) if not np.isnan(numeric.mean()) else None,
                "std_dev": float(numeric.std()) if not np.isnan(numeric.std()) else None,
            })
        column_stats.append(stat)

    user_message = json.dumps({
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns": column_stats,
        "sample": df.head(20).fillna("").to_dict(orient="records"),
    }, default=str)

    return await call_agent_for_json(CLEANER_SYSTEM, user_message, DatasetMeta, model=HAIKU_MODEL)
```

---

### Agent 2 — Infographic Planner (`backend/app/agents/planner.py`)

**Model:** `OPUS_MODEL` | **Input:** `DatasetMeta` | **Output:** `VizPlan`

```python
from app.agents.client import call_agent_for_json, OPUS_MODEL
from app.schemas import DatasetMeta, VizPlan

PLANNER_SYSTEM = """
You are a data visualisation strategist. Given a dataset schema, produce a prioritised
visualisation plan as JSON.

Chart selection rules:
- Distribution of a single continuous column → histogram
- Comparison across ≤20 categories → bar chart
- Trend over time (datetime column exists) → line chart
- Relationship between two continuous columns → scatter plot
- Part-of-whole with ≤8 categories → pie chart
- Correlation across ≥3 continuous columns → heatmap
- Distribution comparison across groups → boxplot

Hard limits:
- Maximum 10 chart items total
- Maximum 2 pie charts
- Never chart ID columns
- No duplicate (x_col, y_col) pairs
- Prioritise columns with highest variance and cross-column relationships

Return JSON exactly:
{
  "items": [
    {
      "id": "chart_1",
      "chart_type": "bar|line|scatter|histogram|pie|heatmap|boxplot|area",
      "title": "Descriptive title",
      "x_col": "column_name",
      "y_col": "column_name or null",
      "color_col": "column_name or null",
      "rationale": "one sentence explaining why this chart",
      "priority": 1
    }
  ]
}
Priority 1 = most important.
"""


async def run_planner(meta: DatasetMeta) -> VizPlan:
    cols_summary = "\n".join(
        f"- {c.name} [{c.type.value}] nulls={c.null_count} unique={c.unique_count} "
        f"sample={c.sample_values[:3]}"
        for c in meta.columns
    )
    user_message = (
        f"Dataset: {meta.row_count} rows, {meta.column_count} columns\n\n"
        f"Columns:\n{cols_summary}"
    )
    return await call_agent_for_json(PLANNER_SYSTEM, user_message, VizPlan, model=OPUS_MODEL)
```

---

### Agent 3 — Infographic Builder (`backend/app/agents/builder.py`)

**Model:** `HAIKU_MODEL` | **Input:** `VizPlanItem` + relevant data | **Output:** `BuiltChart`
Run all charts in parallel with `asyncio.gather`.

```python
import asyncio
import pandas as pd
from app.agents.client import call_agent_for_json, HAIKU_MODEL
from app.schemas import VizPlan, BuiltChart, VizPlanItem
import json

BUILDER_SYSTEM = """
You are a data transformation specialist. Transform raw data into Recharts-ready format.

Return JSON exactly:
{
  "id": "<same id as input plan item>",
  "data": [array of objects for Recharts — correct key names for x/y/color],
  "recharts_config": {
    "chart_component": "bar|line|scatter|histogram|pie|heatmap|boxplot|area",
    "x_data_key": "key name",
    "y_data_key": "key name or null",
    "color_data_key": "key name or null",
    "colors": ["#6366f1","#22d3ee","#f97316","#a3e635","#f43f5e"],
    "x_label": "label",
    "y_label": "label or null"
  }
}

Transformation rules:
- Histogram: bin into 20 equal-width buckets → [{bin: "0-10", count: 42}, ...]
- Heatmap: produce [{row: str, col: str, value: float}, ...]
- All others: include only the relevant columns, limit to 500 rows max
- All numeric values must be rounded to 4 decimal places
"""


async def _build_single_chart(
    item: VizPlanItem, df: pd.DataFrame
) -> BuiltChart | None:
    # Extract only needed columns for this chart
    needed = [c for c in [item.x_col, item.y_col, item.color_col] if c and c in df.columns]
    if not needed:
        return None
    sub_df = df[needed].head(500).dropna()

    user_message = json.dumps({
        "plan_item": item.model_dump(),
        "data": sub_df.to_dict(orient="records"),
    }, default=str)

    result = await call_agent_for_json(BUILDER_SYSTEM, user_message, BuiltChart, model=HAIKU_MODEL)
    result.plan_item = item
    return result


async def run_builder(viz_plan: VizPlan, df: pd.DataFrame) -> list[BuiltChart]:
    tasks = [_build_single_chart(item, df) for item in viz_plan.items]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return [r for r in results if isinstance(r, BuiltChart)]
```

---

### Agent 4 — ML Analyst (`backend/app/agents/ml_analyst.py`)

**No Claude calls here.** All ML runs with scikit-learn. Claude only explains in Agent 5.

```python
import pandas as pd
import numpy as np
from app.schemas import (
    DatasetMeta, ColumnType,
    RegressionResult, ClusterResult, AnomalyResult, CorrelationResult, MLResult,
)
from app.ml.regression import run_regression
from app.ml.clustering import run_clustering
from app.ml.anomaly import run_anomaly
from app.ml.correlation import run_correlation


def select_techniques(meta: DatasetMeta) -> list[str]:
    continuous = [c for c in meta.columns if c.type == ColumnType.continuous]
    techniques = []
    if len(continuous) >= 2:
        techniques.append("correlation")
        techniques.append("clustering")
        techniques.append("regression")
    if len(continuous) >= 3:
        techniques.append("anomaly")
    return techniques


async def run_ml_analyst(df: pd.DataFrame, meta: DatasetMeta) -> list[MLResult]:
    techniques = select_techniques(meta)
    continuous_cols = [c.name for c in meta.columns if c.type == ColumnType.continuous]

    if not continuous_cols:
        return []

    numeric_df = df[continuous_cols].select_dtypes(include="number").dropna()

    # Cap at 2000 rows for performance (random sample if larger)
    if len(numeric_df) > 2000:
        numeric_df = numeric_df.sample(2000, random_state=42)

    results: list[MLResult] = []

    if "correlation" in techniques:
        results.append(run_correlation(numeric_df))

    if "clustering" in techniques:
        results.append(run_clustering(numeric_df))

    if "regression" in techniques:
        results.append(run_regression(numeric_df))

    if "anomaly" in techniques:
        results.append(run_anomaly(numeric_df))

    return results
```

#### `backend/app/ml/regression.py`
```python
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_squared_error
from sklearn.preprocessing import StandardScaler
from app.schemas import RegressionResult


def run_regression(df: pd.DataFrame) -> RegressionResult:
    # Heuristic: last numeric column is the target
    target_col = df.columns[-1]
    feature_cols = list(df.columns[:-1])

    X = df[feature_cols].values
    y = df[target_col].values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42
    )

    model = LinearRegression()
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    return RegressionResult(
        target_column=target_col,
        predictors=feature_cols,
        r2=round(float(r2_score(y_test, y_pred)), 4),
        coefficients={
            col: round(float(coef), 4)
            for col, coef in zip(feature_cols, model.coef_)
        },
        rmse=round(float(np.sqrt(mean_squared_error(y_test, y_pred))), 4),
    )
```

#### `backend/app/ml/clustering.py`
```python
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from app.schemas import ClusterResult


def run_clustering(df: pd.DataFrame) -> ClusterResult:
    scaler = StandardScaler()
    X = scaler.fit_transform(df.values)

    best_k, best_score, best_model = 2, -1.0, None

    for k in range(2, min(6, len(df) // 10 + 1)):
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X)
        if len(set(labels)) < 2:
            continue
        score = float(silhouette_score(X, labels))
        if score > best_score:
            best_k, best_score, best_model = k, score, km

    labels = best_model.labels_.tolist()
    return ClusterResult(
        k=best_k,
        labels=labels,
        inertia=round(float(best_model.inertia_), 4),
        silhouette_score=round(best_score, 4),
    )
```

#### `backend/app/ml/anomaly.py`
```python
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from app.schemas import AnomalyResult


def run_anomaly(df: pd.DataFrame) -> AnomalyResult:
    scaler = StandardScaler()
    X = scaler.fit_transform(df.values)

    clf = IsolationForest(contamination=0.05, random_state=42)
    preds = clf.fit_predict(X)
    scores = (-clf.score_samples(X)).tolist()

    anomaly_indices = [int(i) for i, p in enumerate(preds) if p == -1]
    threshold = round(float(np.percentile(scores, 95)), 4)

    return AnomalyResult(
        anomaly_indices=anomaly_indices,
        scores=[round(float(s), 4) for s in scores],
        threshold=threshold,
        anomaly_count=len(anomaly_indices),
    )
```

#### `backend/app/ml/correlation.py`
```python
import pandas as pd
from app.schemas import CorrelationResult


def run_correlation(df: pd.DataFrame) -> CorrelationResult:
    corr = df.corr(method="pearson")
    matrix = {
        col: {c: round(float(v), 4) for c, v in row.items()}
        for col, row in corr.to_dict().items()
    }

    # Top pairs by |r|, excluding self-correlations
    pairs = []
    seen = set()
    for col_a in corr.columns:
        for col_b in corr.columns:
            if col_a == col_b:
                continue
            key = frozenset([col_a, col_b])
            if key in seen:
                continue
            seen.add(key)
            r = corr.loc[col_a, col_b]
            if not pd.isna(r):
                pairs.append({"col_a": col_a, "col_b": col_b, "r": round(float(r), 4)})

    top_pairs = sorted(pairs, key=lambda x: abs(x["r"]), reverse=True)[:5]

    return CorrelationResult(matrix=matrix, top_pairs=top_pairs)
```

---

### Agent 5 — LLM Explainer (`backend/app/agents/explainer.py`)

**Model:** `OPUS_MODEL` | **Input:** all ML results + meta | **Output:** list of `Insight`

```python
import json
from pydantic import RootModel
from app.agents.client import call_agent_for_json, OPUS_MODEL
from app.schemas import DatasetMeta, MLResult, Insight

InsightList = RootModel[list[Insight]]

EXPLAINER_SYSTEM = """
You are a senior data scientist explaining analysis results to a non-technical business audience.
For EACH ML result provided, produce one Insight.

Rules:
- "headline": one sentence, max 15 words, lead with a specific finding
- "explanation": 2-3 sentences, use concrete numbers, no jargon
- "recommendation": optional, one actionable sentence
- "severity": "finding" for important patterns, "warning" for anomalies/risks, "info" for general

Good headlines:
✓ "Tenure is the strongest predictor of churn (r = 0.84)"
✓ "23 anomalous transactions detected — review rows 45, 102, 887"
✗ "The analysis revealed interesting patterns in the dataset"

Return JSON array: [{ml_result_type, headline, explanation, recommendation, severity}, ...]
"""


async def run_explainer(
    ml_results: list[MLResult], meta: DatasetMeta
) -> list[Insight]:
    if not ml_results:
        return []

    user_message = (
        f"Dataset: {meta.row_count} rows, columns: {[c.name for c in meta.columns]}\n\n"
        f"ML Results:\n{json.dumps([r.model_dump() for r in ml_results], indent=2)}"
    )
    result = await call_agent_for_json(
        EXPLAINER_SYSTEM, user_message, InsightList, model=OPUS_MODEL, max_tokens=8192
    )
    return result.root
```

---

## 9. Orchestrator (`backend/app/agents/orchestrator.py`)

```python
import asyncio
from typing import AsyncGenerator
import pandas as pd
from app.schemas import PipelineEvent, AgentStatuses, AgentStatus
from app.agents.cleaner import run_cleaner
from app.agents.planner import run_planner
from app.agents.builder import run_builder
from app.agents.ml_analyst import run_ml_analyst
from app.agents.explainer import run_explainer
import json


async def run_pipeline(df: pd.DataFrame) -> AsyncGenerator[str, None]:
    """
    Async generator that yields SSE-formatted strings.
    Agents 2 and 4 run in parallel after Agent 1 completes.
    """

    def sse(event: str, payload: dict) -> str:
        data = json.dumps({"event": event, "payload": payload})
        return f"data: {data}\n\n"

    agents = AgentStatuses()

    try:
        # ── Agent 1: Clean ─────────────────────────────────────────────────
        agents.cleaner = AgentStatus.running
        yield sse("progress", {"agents": agents.model_dump()})

        meta = await run_cleaner(df)
        agents.cleaner = AgentStatus.done
        yield sse("progress", {
            "agents": agents.model_dump(),
            "meta": meta.model_dump(),
        })

        # ── Agents 2 + 4: Parallel fan-out ────────────────────────────────
        agents.planner = AgentStatus.running
        agents.ml = AgentStatus.running
        yield sse("progress", {"agents": agents.model_dump()})

        viz_plan_task = asyncio.create_task(run_planner(meta))
        ml_results_task = asyncio.create_task(run_ml_analyst(df, meta))

        viz_plan, ml_results = await asyncio.gather(
            viz_plan_task, ml_results_task, return_exceptions=True
        )

        if isinstance(viz_plan, Exception):
            viz_plan = type("VizPlan", (), {"items": []})()
        if isinstance(ml_results, Exception):
            ml_results = []

        agents.planner = AgentStatus.done
        agents.ml = AgentStatus.done
        yield sse("progress", {
            "agents": agents.model_dump(),
            "viz_plan": viz_plan.model_dump() if hasattr(viz_plan, "model_dump") else {},
            "ml_results": [r.model_dump() for r in ml_results],
        })

        # ── Agent 3: Build charts (parallel per chart) ────────────────────
        agents.builder = AgentStatus.running
        yield sse("progress", {"agents": agents.model_dump()})

        charts = await run_builder(viz_plan, df)
        agents.builder = AgentStatus.done
        yield sse("progress", {
            "agents": agents.model_dump(),
            "charts": [c.model_dump() for c in charts],
        })

        # ── Agent 5: Explain ──────────────────────────────────────────────
        agents.explainer = AgentStatus.running
        yield sse("progress", {"agents": agents.model_dump()})

        insights = await run_explainer(ml_results, meta)
        agents.explainer = AgentStatus.done
        yield sse("progress", {
            "agents": agents.model_dump(),
            "insights": [i.model_dump() for i in insights],
        })

        yield sse("complete", {"message": "Analysis complete"})

    except Exception as e:
        yield sse("error", {"message": str(e)})
```

---

## 10. Analyse Route — SSE Streaming (`backend/app/routers/analyse.py`)

```python
import pandas as pd
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from app.agents.orchestrator import run_pipeline
from app.parsers.csv_parser import parse_csv
from app.parsers.xlsx_parser import parse_xlsx
from app.parsers.json_parser import parse_json
from app.config import get_settings

router = APIRouter()
settings = get_settings()


@router.post("/analyse")
async def analyse(
    file: UploadFile = File(None),
    url: str = Form(None),
    filename: str = Form("upload"),
):
    if not file and not url:
        raise HTTPException(400, "Provide either a file or a URL")

    # ── Parse input ────────────────────────────────────────────────────────
    if file:
        if file.size and file.size > settings.max_file_size_mb * 1024 * 1024:
            raise HTTPException(413, f"File exceeds {settings.max_file_size_mb}MB limit")

        contents = await file.read()
        ext = (file.filename or "").split(".")[-1].lower()

        if ext == "csv":
            df = parse_csv(contents)
        elif ext in ("xlsx", "xls"):
            df = parse_xlsx(contents)
        elif ext == "json":
            df = parse_json(contents)
        else:
            raise HTTPException(415, "Unsupported file type. Use CSV, XLSX, or JSON.")
    else:
        import httpx
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(url)
        df = parse_csv(resp.content)

    if len(df) > settings.max_rows:
        raise HTTPException(413, f"Dataset exceeds {settings.max_rows:,} rows limit")

    if len(df) == 0:
        raise HTTPException(400, "Dataset is empty")

    # ── Stream SSE ─────────────────────────────────────────────────────────
    return StreamingResponse(
        run_pipeline(df),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",   # disables nginx buffering on Render
        },
    )
```

---

## 11. Data Parsers (`backend/app/parsers/`)

```python
# csv_parser.py
import pandas as pd
import io

def parse_csv(content: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(content), low_memory=False)

# xlsx_parser.py
def parse_xlsx(content: bytes) -> pd.DataFrame:
    return pd.read_excel(io.BytesIO(content), engine="openpyxl")

# json_parser.py
def parse_json(content: bytes) -> pd.DataFrame:
    return pd.read_json(io.BytesIO(content))
```

---

## 12. Dependencies (`backend/pyproject.toml`)

```toml
[project]
name = "datapilot-backend"
version = "1.0.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "gunicorn>=22.0.0",
    "anthropic>=0.40.0",
    "pydantic>=2.8.0",
    "pydantic-settings>=2.4.0",
    "pandas>=2.2.0",
    "numpy>=1.26.0",
    "scikit-learn>=1.5.0",
    "scipy>=1.13.0",
    "openpyxl>=3.1.0",
    "python-multipart>=0.0.9",
    "sqlalchemy>=2.0.0",
    "asyncpg>=0.29.0",
    "alembic>=1.13.0",
    "httpx>=0.27.0",
    "nanoid>=2.0.0",
    "arq>=0.25.0",
]

[tool.uv]
dev-dependencies = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "httpx>=0.27.0",
    "pytest-mock>=3.14.0",
]
```

---

## 13. Database (`backend/app/database.py` + `models.py`)

```python
# database.py
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings

settings = get_settings()
engine = create_async_engine(settings.database_url, echo=False, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
```

```python
# models.py
from sqlalchemy import String, Integer, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from datetime import datetime


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    filename: Mapped[str] = mapped_column(String)
    row_count: Mapped[int] = mapped_column(Integer)
    column_count: Mapped[int] = mapped_column(Integer)
    result_json: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
```

---

## 14. Production Server (`backend/Procfile`)

```
web: gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT --timeout 300 --graceful-timeout 30 --max-requests 1000 --max-requests-jitter 100 --access-logfile -
```

---

## 15. Security

- `ANTHROPIC_API_KEY` is server-side only — never sent to frontend
- All endpoints validate with Pydantic v2 before processing
- File: validate MIME + extension + size limit (10MB)
- Rate limiting: use `slowapi` middleware — 10 analyse calls/user/hour
- CORS: locked to `ALLOWED_ORIGINS` env var (Render frontend URL in production)
- SQL injection: impossible — SQLAlchemy ORM only, no raw queries
- Add security headers in `backend/app/middleware/security_headers.py`:

```python
from starlette.middleware.base import BaseHTTPMiddleware

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
```

---

## 16. Frontend SSE Consumer (`frontend/src/api/client.ts`)

```typescript
import { useAnalysisStore } from '@/store/analysisStore'

const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export async function startAnalysis(formData: FormData) {
  const { update } = useAnalysisStore.getState()

  const response = await fetch(`${API_BASE}/api/analyse`, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    const err = await response.json()
    throw new Error(err.detail ?? 'Analysis failed')
  }

  const reader = response.body!.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n\n')
    buffer = lines.pop() ?? ''

    for (const line of lines) {
      if (!line.startsWith('data: ')) continue
      const { event, payload } = JSON.parse(line.slice(6))
      if (event === 'progress') update(payload)
      if (event === 'complete') update({ status: 'done' })
      if (event === 'error') update({ status: 'error', error: payload.message })
    }
  }
}
```

---

## 17. Deployment — Render (Step-by-Step)

### `render.yaml` (Infrastructure as Code — commit this)
```yaml
services:
  - type: web
    name: datapilot-backend
    runtime: python
    region: oregon
    plan: starter
    rootDir: backend
    buildCommand: pip install -r requirements.txt && alembic upgrade head
    startCommand: gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT --timeout 300
    healthCheckPath: /health
    envVars:
      - key: ANTHROPIC_API_KEY
        sync: false          # set manually in Render dashboard
      - key: DATABASE_URL
        fromDatabase:
          name: datapilot-db
          property: connectionString
      - key: ENVIRONMENT
        value: production
      - key: ALLOWED_ORIGINS
        value: https://datapilot-frontend.onrender.com
      - key: JWT_SECRET
        generateValue: true

  - type: web
    name: datapilot-frontend
    runtime: static
    rootDir: frontend
    buildCommand: npm ci && npm run build
    staticPublishPath: dist
    envVars:
      - key: VITE_API_URL
        value: https://datapilot-backend.onrender.com
    headers:
      - path: /*
        name: X-Frame-Options
        value: DENY
    routes:
      - type: rewrite
        source: /*
        destination: /index.html

databases:
  - name: datapilot-db
    databaseName: datapilot
    plan: starter
    region: oregon
```

### Deploy Commands
```bash
# 1. Install Render CLI
npm i -g @render-com/cli

# 2. Login
render login

# 3. Deploy (picks up render.yaml automatically)
render deploy

# 4. Set secret manually in Render dashboard:
#    datapilot-backend → Environment → ANTHROPIC_API_KEY → <your key>

# 5. Run migrations (one-time)
render ssh datapilot-backend
alembic upgrade head
```

### Requirements file for Render (generate from pyproject.toml)
```bash
pip install uv
uv export --no-hashes > backend/requirements.txt
```

---

## 18. Local Development

```bash
# ── Backend ────────────────────────────────────────────────────────────────
cd backend
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# Start local Postgres
docker run --name datapilot-db \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=datapilot \
  -p 5432:5432 -d postgres

# Copy and fill env
cp ../.env.example .env
# Set ANTHROPIC_API_KEY and DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/datapilot

alembic upgrade head
uvicorn app.main:app --reload --port 8000

# ── Frontend ───────────────────────────────────────────────────────────────
cd frontend
npm install
# Set VITE_API_URL=http://localhost:8000 in frontend/.env.local
npm run dev
# → http://localhost:5173
```

---

## 19. Testing

```bash
# Backend tests
cd backend
pytest tests/ -v --asyncio-mode=auto

# Key test files:
# tests/test_parsers.py      — CSV/XLSX/JSON parsing edge cases
# tests/test_ml.py           — regression, clustering, anomaly outputs
# tests/test_agents.py       — mock Anthropic SDK, verify JSON parsing
# tests/test_routes.py       — full API routes via httpx AsyncClient
```

```python
# Example: mock Anthropic in tests
from unittest.mock import AsyncMock, patch

async def test_cleaner_agent():
    mock_response = AsyncMock()
    mock_response.content = [
        type("Block", (), {"type": "text", "text": json.dumps(MOCK_DATASET_META)})()
    ]
    with patch("app.agents.client.get_anthropic_client") as mock_client:
        mock_client.return_value.messages.create = AsyncMock(return_value=mock_response)
        result = await run_cleaner(sample_df)
    assert result.row_count == len(sample_df)
```

---

## 20. Error Handling Standards

```python
# Wrap every agent call — degrade gracefully, never crash the pipeline
async def safe_agent_call(coro, fallback, agent_name: str):
    try:
        return await coro
    except Exception as e:
        import logging
        logging.error(f"[{agent_name}] failed: {e}")
        return fallback
```

Retry on Anthropic rate limits:
```python
import asyncio

async def with_retry(coro_fn, retries=3, base_delay=1.0):
    for attempt in range(retries):
        try:
            return await coro_fn()
        except anthropic.RateLimitError:
            if attempt == retries - 1:
                raise
            await asyncio.sleep(base_delay * (2 ** attempt))
```

---

## 21. Build Order for Claude Code

Build strictly in this sequence:

1. `backend/app/config.py`
2. `backend/app/schemas.py`
3. `backend/app/database.py` + `models.py`
4. `backend/app/parsers/` (csv, xlsx, json)
5. `backend/app/ml/` (regression, clustering, anomaly, correlation)
6. `backend/app/agents/client.py`
7. `backend/app/agents/cleaner.py`
8. `backend/app/agents/planner.py`
9. `backend/app/agents/builder.py`
10. `backend/app/agents/ml_analyst.py`
11. `backend/app/agents/explainer.py`
12. `backend/app/agents/orchestrator.py`
13. `backend/app/routers/` (analyse, upload, history, auth)
14. `backend/app/main.py`
15. `backend/Procfile` + `pyproject.toml`
16. `frontend/src/types/index.ts` (mirrors schemas.py)
17. `frontend/src/store/analysisStore.ts`
18. `frontend/src/api/client.ts`
19. `frontend/src/components/` (ui → upload → dashboard)
20. `frontend/src/App.tsx` + `main.tsx`
21. `render.yaml` + `.env.example`
22. `alembic/` migrations
23. `README.md`

---

## 22. Definition of Done

- [ ] User can drag-and-drop CSV, XLSX, JSON
- [ ] User can paste a URL to a public CSV
- [ ] ProgressStepper shows all 5 agents updating live
- [ ] Dashboard renders ≥ 6 charts for a typical dataset
- [ ] ML panel shows correlation, clustering, anomaly, regression
- [ ] Each ML result has a plain-English Insight card
- [ ] Analysis history persists to PostgreSQL
- [ ] Backend deployed on Render Web Service
- [ ] Frontend deployed on Render Static Site
- [ ] `/health` endpoint returns `{"status": "ok"}`
- [ ] `mypy backend/app --strict` passes
- [ ] No secrets in git (`git log --all --full-history -- "*.env"` is empty)
- [ ] Lighthouse ≥ 80 desktop