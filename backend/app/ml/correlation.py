import pandas as pd

from app.schemas import CorrelationResult


def run_correlation(df: pd.DataFrame) -> CorrelationResult:
    corr = df.corr(method="pearson")
    matrix = {
        col: {c: round(float(v), 4) for c, v in row.items()}
        for col, row in corr.to_dict().items()
    }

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
                pairs.append(
                    {"col_a": col_a, "col_b": col_b, "r": round(float(r), 4)}
                )

    top_pairs = sorted(pairs, key=lambda x: abs(x["r"]), reverse=True)[:5]

    return CorrelationResult(matrix=matrix, top_pairs=top_pairs)
