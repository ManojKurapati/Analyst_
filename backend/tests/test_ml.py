"""Tests for the four scikit-learn-backed ML functions.

Assertions target the *shape* and *valid range* of outputs rather than exact
numeric values — RNG seed pins the data, but the goal is to confirm the
contract (return type, key names, value ranges) defined by the Pydantic
schemas, not to over-specify model behaviour.
"""
from __future__ import annotations

import pandas as pd
import pytest

# The ml modules are imported per-test so collection still succeeds while
# implementations are being built.


# ── Regression ─────────────────────────────────────────────────────────────

class TestRegression:
    def test_returns_regression_result(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.regression import run_regression
        from app.schemas import RegressionResult

        result = run_regression(numeric_df)
        assert isinstance(result, RegressionResult)

    def test_target_is_last_column(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.regression import run_regression

        result = run_regression(numeric_df)
        assert result.target_column == numeric_df.columns[-1]
        assert set(result.predictors) == set(numeric_df.columns[:-1])

    def test_r2_in_valid_range(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.regression import run_regression

        result = run_regression(numeric_df)
        # R² is bounded above by 1.0; can be arbitrarily negative on a bad
        # fit, so only assert the upper bound.
        assert result.r2 <= 1.0

    def test_rmse_non_negative(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.regression import run_regression

        result = run_regression(numeric_df)
        assert result.rmse >= 0.0

    def test_one_coefficient_per_predictor(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.regression import run_regression

        result = run_regression(numeric_df)
        assert set(result.coefficients.keys()) == set(result.predictors)


# ── Clustering ─────────────────────────────────────────────────────────────

class TestClustering:
    def test_returns_cluster_result(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.clustering import run_clustering
        from app.schemas import ClusterResult

        result = run_clustering(numeric_df)
        assert isinstance(result, ClusterResult)

    def test_k_within_search_range(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.clustering import run_clustering

        result = run_clustering(numeric_df)
        assert 2 <= result.k <= 5

    def test_labels_length_matches_rows(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.clustering import run_clustering

        result = run_clustering(numeric_df)
        assert len(result.labels) == len(numeric_df)

    def test_labels_in_range_0_to_k(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.clustering import run_clustering

        result = run_clustering(numeric_df)
        assert min(result.labels) >= 0
        assert max(result.labels) < result.k

    def test_silhouette_in_valid_range(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.clustering import run_clustering

        result = run_clustering(numeric_df)
        assert -1.0 <= result.silhouette_score <= 1.0

    def test_inertia_non_negative(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.clustering import run_clustering

        result = run_clustering(numeric_df)
        assert result.inertia >= 0.0


# ── Anomaly ────────────────────────────────────────────────────────────────

class TestAnomaly:
    def test_returns_anomaly_result(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.anomaly import run_anomaly
        from app.schemas import AnomalyResult

        result = run_anomaly(numeric_df)
        assert isinstance(result, AnomalyResult)

    def test_scores_length_matches_rows(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.anomaly import run_anomaly

        result = run_anomaly(numeric_df)
        assert len(result.scores) == len(numeric_df)

    def test_anomaly_count_matches_indices(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.anomaly import run_anomaly

        result = run_anomaly(numeric_df)
        assert result.anomaly_count == len(result.anomaly_indices)

    def test_anomaly_indices_within_bounds(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.anomaly import run_anomaly

        result = run_anomaly(numeric_df)
        for idx in result.anomaly_indices:
            assert 0 <= idx < len(numeric_df)

    def test_contamination_roughly_5pct(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.anomaly import run_anomaly

        result = run_anomaly(numeric_df)
        # IsolationForest contamination=0.05 — allow generous slack for
        # small samples.
        ratio = result.anomaly_count / len(numeric_df)
        assert 0.0 < ratio < 0.20


# ── Correlation ────────────────────────────────────────────────────────────

class TestCorrelation:
    def test_returns_correlation_result(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.correlation import run_correlation
        from app.schemas import CorrelationResult

        result = run_correlation(numeric_df)
        assert isinstance(result, CorrelationResult)

    def test_matrix_is_square_and_symmetric_in_keys(
        self, numeric_df: pd.DataFrame
    ) -> None:
        from app.ml.correlation import run_correlation

        result = run_correlation(numeric_df)
        cols = set(numeric_df.columns)
        assert set(result.matrix.keys()) == cols
        for row in result.matrix.values():
            assert set(row.keys()) == cols

    def test_diagonal_is_one(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.correlation import run_correlation

        result = run_correlation(numeric_df)
        for col in numeric_df.columns:
            assert result.matrix[col][col] == pytest.approx(1.0, abs=1e-6)

    def test_all_values_in_minus_one_to_one(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.correlation import run_correlation

        result = run_correlation(numeric_df)
        for row in result.matrix.values():
            for v in row.values():
                assert -1.0 <= v <= 1.0

    def test_top_pairs_capped_at_five(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.correlation import run_correlation

        result = run_correlation(numeric_df)
        assert len(result.top_pairs) <= 5

    def test_top_pairs_have_required_keys(self, numeric_df: pd.DataFrame) -> None:
        from app.ml.correlation import run_correlation

        result = run_correlation(numeric_df)
        for pair in result.top_pairs:
            assert {"col_a", "col_b", "r"} <= set(pair.keys())
            assert pair["col_a"] != pair["col_b"]


# ── Orchestration: select_techniques + run_ml_analyst ──────────────────────

class TestMLAnalyst:
    def test_select_techniques_picks_all_for_4_continuous(
        self, numeric_df: pd.DataFrame
    ) -> None:
        from app.agents.ml_analyst import select_techniques
        from app.schemas import ColumnMeta, ColumnType, DatasetMeta

        meta = DatasetMeta(
            row_count=len(numeric_df),
            column_count=4,
            columns=[
                ColumnMeta(
                    name=c, type=ColumnType.continuous,
                    null_count=0, unique_count=len(numeric_df),
                    sample_values=[],
                )
                for c in numeric_df.columns
            ],
            sample=[],
        )
        techniques = select_techniques(meta)
        assert "correlation" in techniques
        assert "clustering" in techniques
        assert "regression" in techniques
        assert "anomaly" in techniques

    def test_select_techniques_empty_for_no_continuous(self) -> None:
        from app.agents.ml_analyst import select_techniques
        from app.schemas import ColumnMeta, ColumnType, DatasetMeta

        meta = DatasetMeta(
            row_count=10,
            column_count=2,
            columns=[
                ColumnMeta(name="a", type=ColumnType.categorical,
                           null_count=0, unique_count=3, sample_values=[]),
                ColumnMeta(name="b", type=ColumnType.id,
                           null_count=0, unique_count=10, sample_values=[]),
            ],
            sample=[],
        )
        assert select_techniques(meta) == []

    @pytest.mark.asyncio
    async def test_run_ml_analyst_returns_list(
        self, sample_df: pd.DataFrame, numeric_df: pd.DataFrame
    ) -> None:
        from app.agents.ml_analyst import run_ml_analyst
        from app.schemas import ColumnMeta, ColumnType, DatasetMeta

        meta = DatasetMeta(
            row_count=len(sample_df),
            column_count=len(numeric_df.columns),
            columns=[
                ColumnMeta(
                    name=c, type=ColumnType.continuous,
                    null_count=0, unique_count=len(sample_df),
                    sample_values=[],
                )
                for c in numeric_df.columns
            ],
            sample=[],
        )
        results = await run_ml_analyst(sample_df, meta)
        assert isinstance(results, list)
        assert len(results) >= 1
