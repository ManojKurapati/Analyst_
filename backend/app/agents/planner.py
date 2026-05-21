from app.agents.client import OPUS_MODEL, call_agent_for_json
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
    return await call_agent_for_json(
        PLANNER_SYSTEM, user_message, VizPlan, model=OPUS_MODEL
    )
