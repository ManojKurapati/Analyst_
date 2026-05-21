import type { Insight, InsightSeverity } from '@/types'

interface Props {
  insights: Insight[]
}

const severityStyles: Record<InsightSeverity, { ring: string; text: string; bg: string; label: string }> = {
  finding: {
    ring: 'ring-accent/50',
    text: 'text-accent',
    bg: 'bg-accent/10',
    label: 'Finding',
  },
  warning: {
    ring: 'ring-amber-500/50',
    text: 'text-amber-400',
    bg: 'bg-amber-500/10',
    label: 'Warning',
  },
  info: {
    ring: 'ring-slate-500/40',
    text: 'text-slate-300',
    bg: 'bg-slate-500/10',
    label: 'Info',
  },
}

const severityOrder: Record<InsightSeverity, number> = {
  warning: 0,
  finding: 1,
  info: 2,
}

export function InsightsPanel({ insights }: Props) {
  if (insights.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-ink-700 bg-ink-900 p-10 text-center text-sm text-slate-500">
        Insights will appear here once the Explainer agent finishes.
      </div>
    )
  }

  const sorted = [...insights].sort(
    (a, b) => severityOrder[a.severity] - severityOrder[b.severity],
  )

  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
      {sorted.map((insight, i) => {
        const styles = severityStyles[insight.severity]
        return (
          <div
            key={i}
            className={`rounded-2xl border border-ink-800 bg-ink-900 p-5 ring-1 ${styles.ring}`}
          >
            <div className="mb-2 flex items-center justify-between gap-3">
              <span
                className={`rounded-md px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${styles.bg} ${styles.text}`}
              >
                {styles.label}
              </span>
              <span className="text-[10px] font-medium uppercase tracking-wide text-slate-500">
                {insight.ml_result_type}
              </span>
            </div>
            <h3 className="text-base font-semibold leading-snug text-slate-100">
              {insight.headline}
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-400">
              {insight.explanation}
            </p>
            {insight.recommendation && (
              <div className="mt-3 rounded-lg border-l-2 border-accent/70 bg-ink-800 px-3 py-2 text-xs text-slate-300">
                <span className="font-semibold text-accent">Recommendation: </span>
                {insight.recommendation}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
