import asyncio
import json
from typing import AsyncGenerator

import pandas as pd

from app.agents.builder import run_builder
from app.agents.cleaner import run_cleaner
from app.agents.client import safe_agent_call
from app.agents.explainer import run_explainer
from app.agents.ml_analyst import run_ml_analyst
from app.agents.planner import run_planner
from app.schemas import AgentStatus, AgentStatuses, VizPlan


def _sse(event: str, payload: dict) -> str:
    return f"data: {json.dumps({'event': event, 'payload': payload})}\n\n"


async def run_pipeline(df: pd.DataFrame) -> AsyncGenerator[str, None]:
    """SSE async generator. Agents 2 and 4 run in parallel after Agent 1."""
    agents = AgentStatuses()

    try:
        # ── Agent 1: Clean ─────────────────────────────────────────────
        agents.cleaner = AgentStatus.running
        yield _sse("progress", {"agents": agents.model_dump()})

        meta = await run_cleaner(df)
        agents.cleaner = AgentStatus.done
        yield _sse("progress", {
            "agents": agents.model_dump(),
            "meta": meta.model_dump(),
        })

        # ── Agents 2 + 4: parallel fan-out ─────────────────────────────
        agents.planner = AgentStatus.running
        agents.ml = AgentStatus.running
        yield _sse("progress", {"agents": agents.model_dump()})

        empty_plan = VizPlan(items=[])
        viz_plan, ml_results = await asyncio.gather(
            safe_agent_call(run_planner(meta), empty_plan, "planner"),
            safe_agent_call(run_ml_analyst(df, meta), [], "ml_analyst"),
        )

        agents.planner = AgentStatus.done
        agents.ml = AgentStatus.done
        yield _sse("progress", {
            "agents": agents.model_dump(),
            "viz_plan": viz_plan.model_dump(),
            "ml_results": [r.model_dump() for r in ml_results],
        })

        # ── Agent 3: Build charts (parallel per chart) ─────────────────
        agents.builder = AgentStatus.running
        yield _sse("progress", {"agents": agents.model_dump()})

        charts = await safe_agent_call(
            run_builder(viz_plan, df), [], "builder"
        )
        agents.builder = AgentStatus.done
        yield _sse("progress", {
            "agents": agents.model_dump(),
            "charts": [c.model_dump() for c in charts],
        })

        # ── Agent 5: Explain ───────────────────────────────────────────
        agents.explainer = AgentStatus.running
        yield _sse("progress", {"agents": agents.model_dump()})

        insights = await safe_agent_call(
            run_explainer(ml_results, meta), [], "explainer"
        )
        agents.explainer = AgentStatus.done
        yield _sse("progress", {
            "agents": agents.model_dump(),
            "insights": [i.model_dump() for i in insights],
        })

        yield _sse("complete", {"message": "Analysis complete"})

    except Exception as e:
        yield _sse("error", {"message": str(e)})
