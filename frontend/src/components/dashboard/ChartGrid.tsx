import type { BuiltChart } from '@/types'
import { ChartCard } from './ChartCard'

interface Props {
  charts: BuiltChart[]
}

export function ChartGrid({ charts }: Props) {
  if (charts.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-ink-700 bg-ink-900 p-10 text-center text-sm text-slate-500">
        Charts will appear here once the Builder agent finishes.
      </div>
    )
  }

  const sorted = [...charts].sort(
    (a, b) => a.plan_item.priority - b.plan_item.priority,
  )

  return (
    <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
      {sorted.map((c) => (
        <ChartCard key={c.id} chart={c} />
      ))}
    </div>
  )
}
