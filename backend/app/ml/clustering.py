import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from app.schemas import ClusterResult


def run_clustering(df: pd.DataFrame) -> ClusterResult:
    scaler = StandardScaler()
    X = scaler.fit_transform(df.values)

    best_k, best_score, best_model = 2, -1.0, None

    for k in range(2, min(6, len(df) // 10 + 1)):
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X)
        if len(set(labels)) < 2:
            continue
        score = float(silhouette_score(X, labels))
        if score > best_score:
            best_k, best_score, best_model = k, score, km

    if best_model is None:
        km = KMeans(n_clusters=2, random_state=42, n_init=10)
        km.fit(X)
        best_model = km
        best_k = 2
        best_score = 0.0

    labels = best_model.labels_.tolist()
    return ClusterResult(
        k=best_k,
        labels=labels,
        inertia=round(float(best_model.inertia_), 4),
        silhouette_score=round(best_score, 4),
    )
