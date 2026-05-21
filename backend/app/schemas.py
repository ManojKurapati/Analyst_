from __future__ import annotations
from typing import Annotated, Any, Literal, Optional
from enum import Enum

from pydantic import BaseModel, Field


# ── Column / Dataset ────────────────────────────────────────────────────────

class ColumnType(str, Enum):
    continuous = "continuous"
    categorical = "categorical"
    datetime = "datetime"
    id = "id"
    text = "text"


class ColumnMeta(BaseModel):
    name: str
    type: ColumnType
    null_count: int
    unique_count: int
    sample_values: list[str | float | int]
    min: Optional[float] = None
    max: Optional[float] = None
    mean: Optional[float] = None
    std_dev: Optional[float] = None


class DatasetMeta(BaseModel):
    row_count: int
    column_count: int
    columns: list[ColumnMeta]
    sample: list[dict[str, Any]]
    issues: list[str] = Field(default_factory=list)


# ── Viz Plan ────────────────────────────────────────────────────────────────

class ChartType(str, Enum):
    bar = "bar"
    line = "line"
    scatter = "scatter"
    histogram = "histogram"
    pie = "pie"
    heatmap = "heatmap"
    boxplot = "boxplot"
    area = "area"


class VizPlanItem(BaseModel):
    id: str
    chart_type: ChartType
    title: str
    x_col: str
    y_col: Optional[str] = None
    color_col: Optional[str] = None
    rationale: str
    priority: int


class VizPlan(BaseModel):
    items: list[VizPlanItem]


# ── Built Chart ─────────────────────────────────────────────────────────────

class RechartsConfig(BaseModel):
    chart_component: ChartType
    x_data_key: str
    y_data_key: Optional[str] = None
    color_data_key: Optional[str] = None
    colors: list[str]
    x_label: str
    y_label: Optional[str] = None


class BuiltChart(BaseModel):
    id: str
    plan_item: VizPlanItem
    data: list[dict[str, Any]]
    recharts_config: RechartsConfig


# ── ML Results ──────────────────────────────────────────────────────────────

class RegressionResult(BaseModel):
    type: Literal["regression"] = "regression"
    target_column: str
    predictors: list[str]
    r2: float
    coefficients: dict[str, float]
    rmse: float


class ClusterResult(BaseModel):
    type: Literal["clustering"] = "clustering"
    k: int
    labels: list[int]
    inertia: float
    silhouette_score: float


class AnomalyResult(BaseModel):
    type: Literal["anomaly"] = "anomaly"
    anomaly_indices: list[int]
    scores: list[float]
    threshold: float
    anomaly_count: int


class CorrelationResult(BaseModel):
    type: Literal["correlation"] = "correlation"
    matrix: dict[str, dict[str, float]]
    top_pairs: list[dict[str, Any]]


MLResult = Annotated[
    RegressionResult | ClusterResult | AnomalyResult | CorrelationResult,
    Field(discriminator="type"),
]


# ── Insights ────────────────────────────────────────────────────────────────

class InsightSeverity(str, Enum):
    info = "info"
    warning = "warning"
    finding = "finding"


class Insight(BaseModel):
    ml_result_type: str
    headline: str
    explanation: str
    recommendation: Optional[str] = None
    severity: InsightSeverity


# ── Pipeline State (SSE events) ─────────────────────────────────────────────

class AgentStatus(str, Enum):
    idle = "idle"
    running = "running"
    done = "done"
    error = "error"


class AgentStatuses(BaseModel):
    cleaner: AgentStatus = AgentStatus.idle
    planner: AgentStatus = AgentStatus.idle
    builder: AgentStatus = AgentStatus.idle
    ml: AgentStatus = AgentStatus.idle
    explainer: AgentStatus = AgentStatus.idle


class PipelineEvent(BaseModel):
    event: str
    payload: dict[str, Any]
