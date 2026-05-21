import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from app.schemas import AnomalyResult


def run_anomaly(df: pd.DataFrame) -> AnomalyResult:
    scaler = StandardScaler()
    X = scaler.fit_transform(df.values)

    clf = IsolationForest(contamination=0.05, random_state=42)
    preds = clf.fit_predict(X)
    scores = (-clf.score_samples(X)).tolist()

    anomaly_indices = [int(i) for i, p in enumerate(preds) if p == -1]
    threshold = round(float(np.percentile(scores, 95)), 4)

    return AnomalyResult(
        anomaly_indices=anomaly_indices,
        scores=[round(float(s), 4) for s in scores],
        threshold=threshold,
        anomaly_count=len(anomaly_indices),
    )
