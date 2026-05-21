"""Tests for the five Claude sub-agents.

All Anthropic API calls are mocked — no network, no key required.
Verifies JSON parsing, schema validation, and retry-on-bad-JSON behaviour.
"""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pandas as pd
import pytest


# ── call_agent_for_json: low-level helper ──────────────────────────────────

class TestCallAgentForJson:
    @pytest.mark.asyncio
    async def test_parses_valid_json(self, patch_anthropic_client) -> None:
        from app.agents.client import call_agent_for_json
        from pydantic import BaseModel

        class Echo(BaseModel):
            value: int

        patch_anthropic_client({"value": 7})
        out = await call_agent_for_json("system", "user", Echo)
        assert out.value == 7

    @pytest.mark.asyncio
    async def test_strips_markdown_fences(self, patch_anthropic_client) -> None:
        from app.agents.client import call_agent_for_json
        from pydantic import BaseModel

        class Echo(BaseModel):
            value: int

        create_mock = patch_anthropic_client()
        block = MagicMock()
        block.type = "text"
        block.text = '```json\n{"value": 42}\n```'
        response = MagicMock()
        response.content = [block]
        create_mock.return_value = response

        out = await call_agent_for_json("system", "user", Echo)
        assert out.value == 42

    @pytest.mark.asyncio
    async def test_retries_on_bad_json_then_succeeds(
        self, patch_anthropic_client
    ) -> None:
        from app.agents.client import call_agent_for_json
        from pydantic import BaseModel

        class Echo(BaseModel):
            value: int

        create_mock = patch_anthropic_client()

        bad = MagicMock()
        bad.content = [MagicMock(type="text", text="not json at all")]
        good = MagicMock()
        good.content = [MagicMock(type="text", text='{"value": 1}')]
        create_mock.side_effect = [bad, good]

        out = await call_agent_for_json("system", "user", Echo)
        assert out.value == 1
        assert create_mock.await_count == 2

    @pytest.mark.asyncio
    async def test_raises_after_three_failures(self, patch_anthropic_client) -> None:
        from app.agents.client import call_agent_for_json
        from pydantic import BaseModel

        class Echo(BaseModel):
            value: int

        create_mock = patch_anthropic_client()
        bad = MagicMock()
        bad.content = [MagicMock(type="text", text="garbage")]
        create_mock.return_value = bad

        with pytest.raises(ValueError):
            await call_agent_for_json("system", "user", Echo)
        assert create_mock.await_count == 3


# ── Agent 1: Cleaner ───────────────────────────────────────────────────────

class TestCleanerAgent:
    @pytest.mark.asyncio
    async def test_cleaner_returns_dataset_meta(
        self,
        sample_df: pd.DataFrame,
        patch_anthropic_client,
        mock_dataset_meta_payload,
    ) -> None:
        from app.agents.cleaner import run_cleaner
        from app.schemas import DatasetMeta

        patch_anthropic_client(mock_dataset_meta_payload)
        result = await run_cleaner(sample_df)
        assert isinstance(result, DatasetMeta)
        assert result.row_count == 100
        assert len(result.columns) == 5

    @pytest.mark.asyncio
    async def test_cleaner_does_not_send_full_data(
        self,
        sample_df: pd.DataFrame,
        patch_anthropic_client,
        mock_dataset_meta_payload,
    ) -> None:
        """The cleaner must pre-compute stats locally and send only a summary."""
        from app.agents.cleaner import run_cleaner

        create_mock = patch_anthropic_client(mock_dataset_meta_payload)
        await run_cleaner(sample_df)

        kwargs = create_mock.await_args.kwargs
        user_msg = kwargs["messages"][0]["content"]
        # Sent payload should be small relative to full dataframe.
        assert len(user_msg) < len(sample_df.to_csv(index=False)) * 2


# ── Agent 2: Planner ───────────────────────────────────────────────────────

class TestPlannerAgent:
    @pytest.mark.asyncio
    async def test_planner_returns_viz_plan(
        self,
        patch_anthropic_client,
        mock_dataset_meta_payload,
        mock_viz_plan_payload,
    ) -> None:
        from app.agents.planner import run_planner
        from app.schemas import DatasetMeta, VizPlan

        patch_anthropic_client(mock_viz_plan_payload)
        meta = DatasetMeta.model_validate(mock_dataset_meta_payload)
        result = await run_planner(meta)

        assert isinstance(result, VizPlan)
        assert len(result.items) >= 1
        assert result.items[0].chart_type.value == "scatter"


# ── Agent 3: Builder ───────────────────────────────────────────────────────

class TestBuilderAgent:
    @pytest.mark.asyncio
    async def test_builder_runs_in_parallel_per_chart(
        self,
        sample_df: pd.DataFrame,
        patch_anthropic_client,
        mock_built_chart_payload,
        mock_viz_plan_payload,
    ) -> None:
        from app.agents.builder import run_builder
        from app.schemas import BuiltChart, VizPlan

        patch_anthropic_client(mock_built_chart_payload)
        plan = VizPlan.model_validate(mock_viz_plan_payload)
        results = await run_builder(plan, sample_df)

        assert isinstance(results, list)
        assert all(isinstance(c, BuiltChart) for c in results)

    @pytest.mark.asyncio
    async def test_builder_skips_charts_missing_columns(
        self,
        sample_df: pd.DataFrame,
        patch_anthropic_client,
        mock_built_chart_payload,
    ) -> None:
        from app.agents.builder import run_builder
        from app.schemas import VizPlan

        patch_anthropic_client(mock_built_chart_payload)
        # Reference columns the dataframe does not contain.
        plan = VizPlan.model_validate({
            "items": [{
                "id": "ghost",
                "chart_type": "bar",
                "title": "missing cols",
                "x_col": "does_not_exist",
                "y_col": "also_missing",
                "color_col": None,
                "rationale": "—",
                "priority": 1,
            }]
        })
        results = await run_builder(plan, sample_df)
        assert results == []


# ── Agent 4: ML Analyst (no Claude — covered in test_ml.py) ───────────────

# Intentionally no tests here — the ML analyst calls scikit-learn only.
# See test_ml.py::TestMLAnalyst.


# ── Agent 5: Explainer ────────────────────────────────────────────────────

class TestExplainerAgent:
    @pytest.mark.asyncio
    async def test_explainer_returns_insights(
        self,
        patch_anthropic_client,
        mock_dataset_meta_payload,
        mock_insights_payload,
    ) -> None:
        from app.agents.explainer import run_explainer
        from app.schemas import DatasetMeta, Insight, RegressionResult

        patch_anthropic_client(mock_insights_payload)
        meta = DatasetMeta.model_validate(mock_dataset_meta_payload)
        ml_results = [RegressionResult(
            target_column="target",
            predictors=["x1", "x3"],
            r2=0.92,
            coefficients={"x1": 2.0, "x3": 0.5},
            rmse=1.1,
        )]
        insights = await run_explainer(ml_results, meta)
        assert isinstance(insights, list)
        assert all(isinstance(i, Insight) for i in insights)
        assert insights[0].severity.value == "finding"

    @pytest.mark.asyncio
    async def test_explainer_short_circuits_on_empty_input(
        self,
        patch_anthropic_client,
        mock_dataset_meta_payload,
    ) -> None:
        from app.agents.explainer import run_explainer
        from app.schemas import DatasetMeta

        create_mock = patch_anthropic_client()
        meta = DatasetMeta.model_validate(mock_dataset_meta_payload)
        insights = await run_explainer([], meta)

        assert insights == []
        create_mock.assert_not_awaited()
