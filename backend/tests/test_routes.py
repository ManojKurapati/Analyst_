"""Route tests via httpx.AsyncClient (ASGITransport).

Mocks the five agents and walks the full /api/analyse SSE flow without
touching the network. Also exercises input validation on /api/analyse and
the /health endpoint.
"""
from __future__ import annotations

import io
import json
from typing import AsyncGenerator
from unittest.mock import AsyncMock, patch

import pandas as pd
import pytest
from httpx import ASGITransport, AsyncClient


# ── Health ─────────────────────────────────────────────────────────────────

class TestHealth:
    @pytest.mark.asyncio
    async def test_health_endpoint(self) -> None:
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


# ── /api/analyse: input validation ─────────────────────────────────────────

class TestAnalyseValidation:
    @pytest.mark.asyncio
    async def test_no_file_and_no_url_returns_400(self) -> None:
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/analyse")
        assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_unsupported_extension_returns_415(self) -> None:
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/analyse",
                files={"file": ("data.txt", b"hello", "text/plain")},
            )
        assert resp.status_code == 415

    @pytest.mark.asyncio
    async def test_empty_dataset_returns_400(self) -> None:
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/analyse",
                files={"file": ("empty.csv", b"a,b,c\n", "text/csv")},
            )
        assert resp.status_code == 400


# ── /api/analyse: full pipeline with mocked agents ─────────────────────────

class TestAnalysePipeline:
    @pytest.mark.asyncio
    async def test_full_flow_streams_progress_then_complete(
        self,
        csv_bytes: bytes,
        mock_dataset_meta_payload,
        mock_viz_plan_payload,
        mock_built_chart_payload,
        mock_insights_payload,
    ) -> None:
        from app.main import app
        from app.schemas import (
            BuiltChart,
            DatasetMeta,
            Insight,
            RegressionResult,
            VizPlan,
        )

        meta = DatasetMeta.model_validate(mock_dataset_meta_payload)
        viz_plan = VizPlan.model_validate(mock_viz_plan_payload)
        charts = [BuiltChart.model_validate(mock_built_chart_payload)]
        ml_results = [RegressionResult(
            target_column="target",
            predictors=["x1", "x3"],
            r2=0.9,
            coefficients={"x1": 2.0, "x3": 0.5},
            rmse=1.0,
        )]
        insights = [Insight.model_validate(p) for p in mock_insights_payload]

        with patch(
            "app.agents.orchestrator.run_cleaner",
            new=AsyncMock(return_value=meta),
        ), patch(
            "app.agents.orchestrator.run_planner",
            new=AsyncMock(return_value=viz_plan),
        ), patch(
            "app.agents.orchestrator.run_ml_analyst",
            new=AsyncMock(return_value=ml_results),
        ), patch(
            "app.agents.orchestrator.run_builder",
            new=AsyncMock(return_value=charts),
        ), patch(
            "app.agents.orchestrator.run_explainer",
            new=AsyncMock(return_value=insights),
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport, base_url="http://test", timeout=30
            ) as client:
                resp = await client.post(
                    "/api/analyse",
                    files={"file": ("data.csv", csv_bytes, "text/csv")},
                )

        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers["content-type"]

        events = _parse_sse(resp.text)
        kinds = [e["event"] for e in events]

        assert "progress" in kinds
        assert kinds[-1] == "complete"

        # Each agent's name should show up at least once in the progress stream.
        running_agents = {
            name
            for e in events if e["event"] == "progress"
            for name, status in e["payload"].get("agents", {}).items()
            if status in ("running", "done")
        }
        assert {"cleaner", "planner", "builder", "ml", "explainer"} <= running_agents

    @pytest.mark.asyncio
    async def test_agent_failure_emits_error_event(self, csv_bytes: bytes) -> None:
        from app.main import app

        with patch(
            "app.agents.orchestrator.run_cleaner",
            new=AsyncMock(side_effect=RuntimeError("cleaner exploded")),
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport, base_url="http://test", timeout=30
            ) as client:
                resp = await client.post(
                    "/api/analyse",
                    files={"file": ("data.csv", csv_bytes, "text/csv")},
                )

        assert resp.status_code == 200  # SSE always opens — error is in-stream
        events = _parse_sse(resp.text)
        assert any(e["event"] == "error" for e in events)


# ── helpers ────────────────────────────────────────────────────────────────

def _parse_sse(text: str) -> list[dict]:
    """Parse an SSE response body into a list of {event, payload} dicts."""
    out = []
    for chunk in text.split("\n\n"):
        chunk = chunk.strip()
        if not chunk.startswith("data: "):
            continue
        out.append(json.loads(chunk[len("data: "):]))
    return out
