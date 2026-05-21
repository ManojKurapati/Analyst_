// Mirrors backend/app/schemas.py — keep field names snake_case to match JSON wire format.

// ── Column / Dataset ────────────────────────────────────────────────────────

export type ColumnType =
  | 'continuous'
  | 'categorical'
  | 'datetime'
  | 'id'
  | 'text'

export interface ColumnMeta {
  name: string
  type: ColumnType
  null_count: number
  unique_count: number
  sample_values: Array<string | number>
  min?: number | null
  max?: number | null
  mean?: number | null
  std_dev?: number | null
}

export interface DatasetMeta {
  row_count: number
  column_count: number
  columns: ColumnMeta[]
  sample: Array<Record<string, unknown>>
  issues: string[]
}

// ── Viz Plan ────────────────────────────────────────────────────────────────

export type ChartType =
  | 'bar'
  | 'line'
  | 'scatter'
  | 'histogram'
  | 'pie'
  | 'heatmap'
  | 'boxplot'
  | 'area'

export interface VizPlanItem {
  id: string
  chart_type: ChartType
  title: string
  x_col: string
  y_col?: string | null
  color_col?: string | null
  rationale: string
  priority: number
}

export interface VizPlan {
  items: VizPlanItem[]
}

// ── Built Chart ─────────────────────────────────────────────────────────────

export interface RechartsConfig {
  chart_component: ChartType
  x_data_key: string
  y_data_key?: string | null
  color_data_key?: string | null
  colors: string[]
  x_label: string
  y_label?: string | null
}

export interface BuiltChart {
  id: string
  plan_item: VizPlanItem
  data: Array<Record<string, unknown>>
  recharts_config: RechartsConfig
}

// ── ML Results ──────────────────────────────────────────────────────────────

export interface RegressionResult {
  type: 'regression'
  target_column: string
  predictors: string[]
  r2: number
  coefficients: Record<string, number>
  rmse: number
}

export interface ClusterResult {
  type: 'clustering'
  k: number
  labels: number[]
  inertia: number
  silhouette_score: number
}

export interface AnomalyResult {
  type: 'anomaly'
  anomaly_indices: number[]
  scores: number[]
  threshold: number
  anomaly_count: number
}

export interface CorrelationResult {
  type: 'correlation'
  matrix: Record<string, Record<string, number>>
  top_pairs: Array<{ col_a: string; col_b: string; r: number }>
}

export type MLResult =
  | RegressionResult
  | ClusterResult
  | AnomalyResult
  | CorrelationResult

// ── Insights ────────────────────────────────────────────────────────────────

export type InsightSeverity = 'info' | 'warning' | 'finding'

export interface Insight {
  ml_result_type: string
  headline: string
  explanation: string
  recommendation?: string | null
  severity: InsightSeverity
}

// ── Pipeline State (SSE events) ─────────────────────────────────────────────

export type AgentStatus = 'idle' | 'running' | 'done' | 'error'

export interface AgentStatuses {
  cleaner: AgentStatus
  planner: AgentStatus
  builder: AgentStatus
  ml: AgentStatus
  explainer: AgentStatus
}

export interface PipelineEvent {
  event: 'progress' | 'complete' | 'error'
  payload: Record<string, unknown>
}
