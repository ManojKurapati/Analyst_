import { useAnalysisStore } from '@/store/analysisStore'
import { ProgressStepper } from './ProgressStepper'
import { ChartGrid } from './ChartGrid'
import { MLPanel } from './MLPanel'
import { InsightsPanel } from './InsightsPanel'

export function DashboardShell() {
  const { agents, charts, ml_results, insights, meta, status, error, reset } =
    useAnalysisStore()

  return (
    <div className="space-y-6">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-100">Analysis</h2>
          {meta && (
            <p className="mt-1 text-sm text-slate-400">
              {meta.row_count.toLocaleString()} rows · {meta.column_count} columns
              {meta.issues.length > 0 && (
                <span className="ml-2 rounded-md bg-amber-500/10 px-2 py-0.5 text-xs text-amber-400">
                  {meta.issues.length} issue{meta.issues.length === 1 ? '' : 's'}
                </span>
              )}
            </p>
          )}
        </div>
        <button
          onClick={reset}
          className="rounded-lg border border-ink-700 bg-ink-900 px-3 py-1.5 text-xs text-slate-300 hover:border-accent hover:text-accent"
        >
          New analysis
        </button>
      </header>

      <ProgressStepper agents={agents} />

      {status === 'error' && error && (
        <div className="rounded-2xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      {meta && meta.issues.length > 0 && (
        <details className="rounded-2xl border border-ink-800 bg-ink-900 p-4">
          <summary className="cursor-pointer text-sm font-semibold text-slate-300">
            Data quality issues ({meta.issues.length})
          </summary>
          <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-slate-400">
            {meta.issues.map((issue, i) => (
              <li key={i}>{issue}</li>
            ))}
          </ul>
        </details>
      )}

      <Section title="Insights">
        <InsightsPanel insights={insights} />
      </Section>

      <Section title="Charts">
        <ChartGrid charts={charts} />
      </Section>

      <Section title="ML analysis">
        <MLPanel results={ml_results} />
      </Section>
    </div>
  )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <h3 className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
        {title}
      </h3>
      {children}
    </section>
  )
}
