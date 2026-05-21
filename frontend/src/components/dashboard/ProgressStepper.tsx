import type { AgentStatus, AgentStatuses } from '@/types'

const STEPS: Array<{ key: keyof AgentStatuses; label: string }> = [
  { key: 'cleaner', label: 'Clean' },
  { key: 'planner', label: 'Plan' },
  { key: 'builder', label: 'Build' },
  { key: 'ml', label: 'Analyse' },
  { key: 'explainer', label: 'Explain' },
]

const statusStyles: Record<AgentStatus, string> = {
  idle: 'border-ink-700 bg-ink-800 text-slate-500',
  running: 'border-accent bg-accent/20 text-accent animate-pulse',
  done: 'border-emerald-500 bg-emerald-500/20 text-emerald-400',
  error: 'border-rose-500 bg-rose-500/20 text-rose-400',
}

const lineStyles: Record<AgentStatus, string> = {
  idle: 'bg-ink-700',
  running: 'bg-gradient-to-r from-emerald-500 to-accent',
  done: 'bg-emerald-500',
  error: 'bg-rose-500',
}

interface Props {
  agents: AgentStatuses
}

export function ProgressStepper({ agents }: Props) {
  return (
    <div className="rounded-2xl border border-ink-800 bg-ink-900 p-6">
      <div className="flex items-center justify-between">
        {STEPS.map((step, i) => {
          const status = agents[step.key]
          return (
            <div key={step.key} className="flex flex-1 items-center last:flex-none">
              <div className="flex flex-col items-center gap-2">
                <div
                  className={`flex h-10 w-10 items-center justify-center rounded-full border-2 text-sm font-semibold transition ${statusStyles[status]}`}
                >
                  {status === 'done' ? '✓' : i + 1}
                </div>
                <span className="text-xs font-medium uppercase tracking-wide text-slate-400">
                  {step.label}
                </span>
              </div>
              {i < STEPS.length - 1 && (
                <div className={`mx-2 h-0.5 flex-1 rounded ${lineStyles[status]}`} />
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
