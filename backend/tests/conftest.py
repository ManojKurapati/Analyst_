"""Shared pytest fixtures for the DataPilot backend test suite.

Sets dummy environment variables so `app.config.Settings` instantiates without
real secrets, then provides reusable sample data and Anthropic-mock helpers.
"""
from __future__ import annotations

import io
import json
import os
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pandas as pd
import pytest

# ── Env: must be set BEFORE any `from app...` import ─────────────────────────
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key-not-real")
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/test"
)
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-for-unit-tests-only")
os.environ.setdefault("ENVIRONMENT", "development")
os.environ.setdefault("ALLOWED_ORIGINS", "http://localhost:5173")


# ── Sample DataFrame ────────────────────────────────────────────────────────

@pytest.fixture
def sample_df() -> pd.DataFrame:
    """A deterministic mixed-type DataFrame for ML and agent tests.

    100 rows, four continuous columns with engineered correlations + one
    categorical column. Seeded RNG so all assertions are reproducible.
    """
    import numpy as np

    rng = np.random.default_rng(seed=42)
    n = 100
    x1 = rng.normal(loc=10.0, scale=2.0, size=n)
    x2 = x1 * 0.8 + rng.normal(loc=0.0, scale=0.5, size=n)   # strong corr with x1
    x3 = rng.normal(loc=50.0, scale=10.0, size=n)
    target = 2.0 * x1 + 0.5 * x3 + rng.normal(0.0, 1.0, size=n)
    category = rng.choice(["A", "B", "C"], size=n)

    return pd.DataFrame({
        "x1": x1,
        "x2": x2,
        "x3": x3,
        "target": target,
        "category": category,
    })


@pytest.fixture
def numeric_df(sample_df: pd.DataFrame) -> pd.DataFrame:
    """Just the continuous columns from sample_df — what ml/* functions expect."""
    return sample_df[["x1", "x2", "x3", "target"]].copy()


# ── CSV / XLSX / JSON byte fixtures ─────────────────────────────────────────

@pytest.fixture
def csv_bytes(sample_df: pd.DataFrame) -> bytes:
    buf = io.StringIO()
    sample_df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


@pytest.fixture
def xlsx_bytes(sample_df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    sample_df.to_excel(buf, index=False, engine="openpyxl")
    return buf.getvalue()


@pytest.fixture
def json_bytes(sample_df: pd.DataFrame) -> bytes:
    return sample_df.to_json(orient="records").encode("utf-8")


# ── Anthropic SDK mocks ─────────────────────────────────────────────────────

def make_anthropic_response(payload: dict | list) -> MagicMock:
    """Build a fake `anthropic.types.Message`-shaped response that
    `call_agent_for_json` can parse: `response.content[0].text` is JSON.
    """
    block = MagicMock()
    block.type = "text"
    block.text = json.dumps(payload)
    response = MagicMock()
    response.content = [block]
    return response


@pytest.fixture
def mock_anthropic_response():
    """Returns a factory so individual tests can supply different payloads."""
    return make_anthropic_response


@pytest.fixture
def patch_anthropic_client(monkeypatch):
    """Patch `get_anthropic_client` so no real network call is made.

    Yields the async-mock `.messages.create` so tests can program return values
    or assert call arguments.
    """
    create_mock = AsyncMock()

    def _install(payload: dict | list | None = None) -> AsyncMock:
        if payload is not None:
            create_mock.return_value = make_anthropic_response(payload)
        client = MagicMock()
        client.messages = MagicMock()
        client.messages.create = create_mock

        # Patch every import site to be safe.
        try:
            import app.agents.client as client_mod

            monkeypatch.setattr(client_mod, "get_anthropic_client", lambda: client)
        except ImportError:
            pass
        return create_mock

    return _install


# ── ML result fixtures for the explainer / route tests ─────────────────────

@pytest.fixture
def mock_dataset_meta_payload() -> dict[str, Any]:
    return {
        "row_count": 100,
        "column_count": 5,
        "columns": [
            {
                "name": "x1", "type": "continuous", "null_count": 0,
                "unique_count": 100, "sample_values": [10.1, 9.8, 11.2],
                "min": 5.0, "max": 15.0, "mean": 10.0, "std_dev": 2.0,
            },
            {
                "name": "x2", "type": "continuous", "null_count": 0,
                "unique_count": 100, "sample_values": [8.0, 7.9, 9.1],
                "min": 4.0, "max": 12.0, "mean": 8.0, "std_dev": 1.6,
            },
            {
                "name": "x3", "type": "continuous", "null_count": 0,
                "unique_count": 100, "sample_values": [50.5, 48.2, 51.7],
                "min": 30.0, "max": 70.0, "mean": 50.0, "std_dev": 10.0,
            },
            {
                "name": "target", "type": "continuous", "null_count": 0,
                "unique_count": 100, "sample_values": [45.0, 44.0, 46.0],
                "min": 35.0, "max": 55.0, "mean": 45.0, "std_dev": 5.0,
            },
            {
                "name": "category", "type": "categorical", "null_count": 0,
                "unique_count": 3, "sample_values": ["A", "B", "C"],
                "min": None, "max": None, "mean": None, "std_dev": None,
            },
        ],
        "sample": [],
        "issues": [],
    }


@pytest.fixture
def mock_viz_plan_payload() -> dict[str, Any]:
    return {
        "items": [
            {
                "id": "chart_1",
                "chart_type": "scatter",
                "title": "x1 vs target",
                "x_col": "x1",
                "y_col": "target",
                "color_col": None,
                "rationale": "Visualise the relationship between predictor and target",
                "priority": 1,
            },
        ]
    }


@pytest.fixture
def mock_built_chart_payload() -> dict[str, Any]:
    return {
        "id": "chart_1",
        "plan_item": {
            "id": "chart_1",
            "chart_type": "scatter",
            "title": "x1 vs target",
            "x_col": "x1",
            "y_col": "target",
            "color_col": None,
            "rationale": "rationale",
            "priority": 1,
        },
        "data": [{"x1": 10.0, "target": 45.0}, {"x1": 11.0, "target": 47.0}],
        "recharts_config": {
            "chart_component": "scatter",
            "x_data_key": "x1",
            "y_data_key": "target",
            "color_data_key": None,
            "colors": ["#6366f1", "#22d3ee", "#f97316"],
            "x_label": "x1",
            "y_label": "target",
        },
    }


@pytest.fixture
def mock_insights_payload() -> list[dict[str, Any]]:
    return [
        {
            "ml_result_type": "regression",
            "headline": "x1 strongly predicts target (R² = 0.92)",
            "explanation": "Linear regression shows x1 explains 92% of variance in target.",
            "recommendation": "Focus on x1 when forecasting target.",
            "severity": "finding",
        }
    ]
