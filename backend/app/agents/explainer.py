import json

from pydantic import RootModel

from app.agents.client import OPUS_MODEL, call_agent_for_json
from app.schemas import DatasetMeta, Insight, MLResult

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
        f"Dataset: {meta.row_count} rows, "
        f"columns: {[c.name for c in meta.columns]}\n\n"
        f"ML Results:\n"
        f"{json.dumps([r.model_dump() for r in ml_results], indent=2)}"
    )
    result = await call_agent_for_json(
        EXPLAINER_SYSTEM,
        user_message,
        InsightList,
        model=OPUS_MODEL,
        max_tokens=8192,
    )
    return result.root
