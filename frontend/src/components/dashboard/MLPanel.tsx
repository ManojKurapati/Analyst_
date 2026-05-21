import type {
  AnomalyResult,
  ClusterResult,
  CorrelationResult,
  MLResult,
  RegressionResult,
} from '@/types'

interface Props {
  results: MLResult[]
}

export function MLPanel({ results }: Props) {
  if (results.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-ink-700 bg-ink-900 p-10 text-center text-sm text-slate-500">
        ML analysis will appear here once the Analyst agent finishes.
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
      {results.map((r, i) => {
        switch (r.type) {
          case 'correlation':
            return <CorrelationCard key={i} r={r} />
          case 'regression':
            return <RegressionCard key={i} r={r} />
          case 'clustering':
            return <ClusterCard key={i} r={r} />
          case 'anomaly':
            return <AnomalyCard key={i} r={r} />
        }
      })}
    </div>
  )
}

function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-ink-800 bg-ink-900 p-5">
      <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-400">{title}</h3>
      {children}
    </div>
  )
}

function CorrelationCard({ r }: { r: CorrelationResult }) {
  const cols = Object.keys(r.matrix)
  const baseColor = '#22d3ee'

  return (
    <Card title="Correlation">
      <div className="overflow-auto">
        <div
          className="grid gap-1 text-[10px]"
          style={{ gridTemplateColumns: `auto repeat(${cols.length}, minmax(48px, 1fr))` }}
        >
          <div />
          {cols.map((c) => (
            <div key={c} className="truncate px-1 py-1 text-center font-medium text-slate-400">
              {c}
            </div>
          ))}
          {cols.map((row) => (
            <div key={row} className="contents">
              <div className="truncate px-2 py-2 text-right font-medium text-slate-400">{row}</div>
              {cols.map((col) => {
                const v = r.matrix[row]?.[col] ?? 0
                const a = 0.1 + Math.min(1, Math.abs(v)) * 0.7
                const color = v >= 0 ? hexAlpha(baseColor, a) : hexAlpha('#f43f5e', a)
                return (
                  <div
                    key={col}
                    className="flex items-center justify-center rounded-sm px-1 py-2 text-slate-100"
                    style={{ background: color }}
                    title={`${row} / ${col}: ${v.toFixed(3)}`}
                  >
                    {v.toFixed(2)}
                  </div>
                )
              })}
            </div>
          ))}
        </div>
      </div>

      {r.top_pairs.length > 0 && (
        <div className="mt-4">
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
            Top pairs
          </h4>
          <ul className="space-y-1">
            {r.top_pairs.map((p, i) => (
              <li key={i} className="flex items-center justify-between text-xs text-slate-300">
                <span>
                  {p.col_a} ↔ {p.col_b}
                </span>
                <span className="font-mono text-accent">{p.r.toFixed(3)}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  )
}

function RegressionCard({ r }: { r: RegressionResult }) {
  const sorted = Object.entries(r.coefficients).sort(
    (a, b) => Math.abs(b[1]) - Math.abs(a[1]),
  )
  const maxAbs = Math.max(...sorted.map(([, v]) => Math.abs(v)), 1e-9)

  return (
    <Card title="Regression">
      <div className="mb-4 grid grid-cols-3 gap-3 text-center">
        <Stat label="Target" value={r.target_column} mono={false} />
        <Stat label="R²" value={r.r2.toFixed(3)} />
        <Stat label="RMSE" value={r.rmse.toFixed(3)} />
      </div>
      <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
        Coefficients
      </h4>
      <ul className="space-y-2">
        {sorted.map(([col, coef]) => {
          const pct = (Math.abs(coef) / maxAbs) * 100
          const positive = coef >= 0
          return (
            <li key={col} className="text-xs">
              <div className="mb-0.5 flex items-center justify-between">
                <span className="truncate text-slate-300">{col}</span>
                <span className={`font-mono ${positive ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {coef.toFixed(3)}
                </span>
              </div>
              <div className="h-1.5 overflow-hidden rounded-full bg-ink-800">
                <div
                  className={`h-full ${positive ? 'bg-emerald-500' : 'bg-rose-500'}`}
                  style={{ width: `${pct}%` }}
                />
              </div>
            </li>
          )
        })}
      </ul>
    </Card>
  )
}

function ClusterCard({ r }: { r: ClusterResult }) {
  const counts = new Map<number, number>()
  for (const lbl of r.labels) counts.set(lbl, (counts.get(lbl) ?? 0) + 1)
  const total = r.labels.length || 1
  const palette = ['#6366f1', '#22d3ee', '#f97316', '#a3e635', '#f43f5e', '#a855f7']

  return (
    <Card title="Clustering">
      <div className="mb-4 grid grid-cols-3 gap-3 text-center">
        <Stat label="k" value={String(r.k)} />
        <Stat label="Silhouette" value={r.silhouette_score.toFixed(3)} />
        <Stat label="Inertia" value={r.inertia.toFixed(1)} />
      </div>
      <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
        Cluster sizes
      </h4>
      <div className="flex h-3 w-full overflow-hidden rounded-full bg-ink-800">
        {Array.from(counts.entries())
          .sort((a, b) => a[0] - b[0])
          .map(([k, c], i) => (
            <div
              key={k}
              title={`Cluster ${k}: ${c} (${((c / total) * 100).toFixed(1)}%)`}
              style={{ width: `${(c / total) * 100}%`, background: palette[i % palette.length] }}
            />
          ))}
      </div>
      <ul className="mt-3 space-y-1">
        {Array.from(counts.entries())
          .sort((a, b) => a[0] - b[0])
          .map(([k, c], i) => (
            <li key={k} className="flex items-center justify-between text-xs">
              <span className="flex items-center gap-2 text-slate-300">
                <span
                  className="inline-block h-2 w-2 rounded-full"
                  style={{ background: palette[i % palette.length] }}
                />
                Cluster {k}
              </span>
              <span className="font-mono text-slate-400">
                {c} ({((c / total) * 100).toFixed(1)}%)
              </span>
            </li>
          ))}
      </ul>
    </Card>
  )
}

function AnomalyCard({ r }: { r: AnomalyResult }) {
  const sample = r.anomaly_indices.slice(0, 12)
  return (
    <Card title="Anomalies">
      <div className="mb-4 grid grid-cols-3 gap-3 text-center">
        <Stat label="Flagged" value={String(r.anomaly_count)} />
        <Stat label="Threshold" value={r.threshold.toFixed(3)} />
        <Stat
          label="Rate"
          value={
            r.scores.length
              ? `${((r.anomaly_count / r.scores.length) * 100).toFixed(1)}%`
              : '—'
          }
        />
      </div>
      <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
        Flagged row indices
      </h4>
      <div className="flex flex-wrap gap-1.5">
        {sample.map((i) => (
          <span
            key={i}
            className="rounded-md bg-rose-500/15 px-2 py-0.5 font-mono text-[11px] text-rose-300"
          >
            {i}
          </span>
        ))}
        {r.anomaly_indices.length > sample.length && (
          <span className="rounded-md bg-ink-800 px-2 py-0.5 font-mono text-[11px] text-slate-400">
            +{r.anomaly_indices.length - sample.length} more
          </span>
        )}
      </div>
    </Card>
  )
}

function Stat({ label, value, mono = true }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="rounded-lg bg-ink-800 px-2 py-3">
      <div className="text-[10px] font-medium uppercase tracking-wide text-slate-500">{label}</div>
      <div className={`mt-1 truncate text-sm ${mono ? 'font-mono' : ''} text-slate-100`}>{value}</div>
    </div>
  )
}

function hexAlpha(hex: string, alpha: number): string {
  const m = hex.replace('#', '')
  const r = parseInt(m.slice(0, 2), 16)
  const g = parseInt(m.slice(2, 4), 16)
  const b = parseInt(m.slice(4, 6), 16)
  return `rgba(${r}, ${g}, ${b}, ${alpha})`
}
