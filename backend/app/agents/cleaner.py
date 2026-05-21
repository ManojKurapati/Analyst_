import json

import numpy as np
import pandas as pd

from app.agents.client import HAIKU_MODEL, call_agent_for_json
from app.schemas import DatasetMeta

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

    column_stats = []
    for col in df.columns:
        series = df[col]
        numeric = pd.to_numeric(series, errors="coerce")
        is_numeric = numeric.notna().sum() > len(series) * 0.8

        stat: dict = {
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

    user_message = json.dumps(
        {
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns": column_stats,
            "sample": df.head(20).fillna("").to_dict(orient="records"),
        },
        default=str,
    )

    return await call_agent_for_json(
        CLEANER_SYSTEM, user_message, DatasetMeta, model=HAIKU_MODEL
    )
