import asyncio
import json

import pandas as pd

from app.agents.client import HAIKU_MODEL, call_agent_for_json
from app.schemas import BuiltChart, VizPlan, VizPlanItem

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
    needed = [
        c for c in [item.x_col, item.y_col, item.color_col]
        if c and c in df.columns
    ]
    if not needed:
        return None
    sub_df = df[needed].head(500).dropna()

    user_message = json.dumps(
        {
            "plan_item": item.model_dump(),
            "data": sub_df.to_dict(orient="records"),
        },
        default=str,
    )

    result = await call_agent_for_json(
        BUILDER_SYSTEM, user_message, BuiltChart, model=HAIKU_MODEL
    )
    result.plan_item = item
    return result


async def run_builder(viz_plan: VizPlan, df: pd.DataFrame) -> list[BuiltChart]:
    tasks = [_build_single_chart(item, df) for item in viz_plan.items]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return [r for r in results if isinstance(r, BuiltChart)]
