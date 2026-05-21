import pandas as pd

from app.ml.anomaly import run_anomaly
from app.ml.clustering import run_clustering
from app.ml.correlation import run_correlation
from app.ml.regression import run_regression
from app.schemas import ColumnType, DatasetMeta, MLResult


def select_techniques(meta: DatasetMeta) -> list[str]:
    continuous = [c for c in meta.columns if c.type == ColumnType.continuous]
    techniques: list[str] = []
    if len(continuous) >= 2:
        techniques.append("correlation")
        techniques.append("clustering")
        techniques.append("regression")
    if len(continuous) >= 3:
        techniques.append("anomaly")
    return techniques


async def run_ml_analyst(
    df: pd.DataFrame, meta: DatasetMeta
) -> list[MLResult]:
    techniques = select_techniques(meta)
    continuous_cols = [
        c.name for c in meta.columns if c.type == ColumnType.continuous
    ]

    if not continuous_cols:
        return []

    numeric_df = df[continuous_cols].select_dtypes(include="number").dropna()

    if len(numeric_df) > 2000:
        numeric_df = numeric_df.sample(2000, random_state=42)

    if len(numeric_df) < 2:
        return []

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
