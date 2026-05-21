import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts'
import type { BuiltChart } from '@/types'

interface Props {
  chart: BuiltChart
}

const FALLBACK_COLORS = ['#6366f1', '#22d3ee', '#f97316', '#a3e635', '#f43f5e']

export function ChartCard({ chart }: Props) {
  const { recharts_config: cfg, data, plan_item } = chart
  const colors = cfg.colors.length ? cfg.colors : FALLBACK_COLORS

  return (
    <div className="rounded-2xl border border-ink-800 bg-ink-900 p-5">
      <div className="mb-3 flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="truncate text-base font-semibold text-slate-100">
            {plan_item.title}
          </h3>
          <p className="mt-1 line-clamp-2 text-xs text-slate-400">{plan_item.rationale}</p>
        </div>
        <span className="rounded-md bg-ink-800 px-2 py-1 text-[10px] font-medium uppercase tracking-wide text-slate-400">
          {plan_item.chart_type}
        </span>
      </div>

      <div className="h-72 w-full">
        {cfg.chart_component === 'heatmap' ? (
          <HeatmapView data={data} colors={colors} />
        ) : cfg.chart_component === 'boxplot' ? (
          <BoxplotView chart={chart} colors={colors} />
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            {renderChart(chart, colors)}
          </ResponsiveContainer>
        )}
      </div>
    </div>
  )
}

function renderChart(chart: BuiltChart, colors: string[]) {
  const { recharts_config: cfg, data } = chart
  const x = cfg.x_data_key
  const y = cfg.y_data_key ?? undefined

  const axis = (
    <>
      <CartesianGrid stroke="#252a3f" strokeDasharray="3 3" />
      <XAxis
        dataKey={x}
        stroke="#94a3b8"
        fontSize={11}
        label={{ value: cfg.x_label, position: 'insideBottom', offset: -4, fill: '#64748b', fontSize: 11 }}
      />
      <YAxis
        stroke="#94a3b8"
        fontSize={11}
        label={
          cfg.y_label
            ? { value: cfg.y_label, angle: -90, position: 'insideLeft', fill: '#64748b', fontSize: 11 }
            : undefined
        }
      />
      <Tooltip
        contentStyle={{ background: '#11131f', border: '1px solid #252a3f', borderRadius: 8, fontSize: 12 }}
        labelStyle={{ color: '#cbd5e1' }}
      />
    </>
  )

  switch (cfg.chart_component) {
    case 'bar':
    case 'histogram':
      return (
        <BarChart data={data}>
          {axis}
          <Bar dataKey={y ?? 'count'} fill={colors[0]} radius={[4, 4, 0, 0]} />
        </BarChart>
      )
    case 'line':
      return (
        <LineChart data={data}>
          {axis}
          <Line type="monotone" dataKey={y ?? 'value'} stroke={colors[0]} strokeWidth={2} dot={false} />
        </LineChart>
      )
    case 'area':
      return (
        <AreaChart data={data}>
          {axis}
          <Area type="monotone" dataKey={y ?? 'value'} stroke={colors[0]} fill={colors[0]} fillOpacity={0.3} />
        </AreaChart>
      )
    case 'scatter':
      return (
        <ScatterChart>
          {axis}
          <ZAxis range={[40, 120]} />
          <Scatter data={data} fill={colors[0]} />
        </ScatterChart>
      )
    case 'pie':
      return (
        <PieChart>
          <Tooltip
            contentStyle={{ background: '#11131f', border: '1px solid #252a3f', borderRadius: 8, fontSize: 12 }}
          />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          <Pie
            data={data}
            dataKey={y ?? 'value'}
            nameKey={x}
            outerRadius={90}
            innerRadius={45}
            label={(entry) => String(entry[x] ?? '')}
          >
            {data.map((_, i) => (
              <Cell key={i} fill={colors[i % colors.length]} />
            ))}
          </Pie>
        </PieChart>
      )
    default:
      return (
        <BarChart data={data}>
          {axis}
          <Bar dataKey={y ?? 'value'} fill={colors[0]} />
        </BarChart>
      )
  }
}

// ── Heatmap as CSS grid ─────────────────────────────────────────────────────

function HeatmapView({ data, colors }: { data: Array<Record<string, unknown>>; colors: string[] }) {
  const rows = Array.from(new Set(data.map((d) => String(d.row))))
  const cols = Array.from(new Set(data.map((d) => String(d.col))))
  const values = data
    .map((d) => Number(d.value))
    .filter((v) => !Number.isNaN(v))
  const min = Math.min(...values, 0)
  const max = Math.max(...values, 1)
  const range = max - min || 1
  const baseColor = colors[0] ?? '#6366f1'

  const lookup = new Map<string, number>()
  for (const d of data) {
    lookup.set(`${d.row}::${d.col}`, Number(d.value))
  }

  return (
    <div className="h-full w-full overflow-auto">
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
        {rows.map((r) => (
          <div key={r} className="contents">
            <div className="truncate px-2 py-2 text-right font-medium text-slate-400">{r}</div>
            {cols.map((c) => {
              const v = lookup.get(`${r}::${c}`)
              const t = v === undefined ? 0 : (v - min) / range
              return (
                <div
                  key={c}
                  className="flex items-center justify-center rounded-sm px-1 py-2 text-slate-100"
                  style={{
                    background: v === undefined ? '#11131f' : hexWithAlpha(baseColor, 0.15 + 0.75 * t),
                  }}
                  title={`${r} / ${c}: ${v ?? '—'}`}
                >
                  {v === undefined ? '' : v.toFixed(2)}
                </div>
              )
            })}
          </div>
        ))}
      </div>
    </div>
  )
}

function hexWithAlpha(hex: string, alpha: number): string {
  const a = Math.max(0, Math.min(1, alpha))
  const m = hex.replace('#', '')
  const r = parseInt(m.slice(0, 2), 16)
  const g = parseInt(m.slice(2, 4), 16)
  const b = parseInt(m.slice(4, 6), 16)
  return `rgba(${r}, ${g}, ${b}, ${a})`
}

// ── Boxplot fallback (Recharts has no boxplot; render summary bars) ─────────

function BoxplotView({ chart, colors }: { chart: BuiltChart; colors: string[] }) {
  const { data, recharts_config: cfg } = chart
  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={data}>
        <CartesianGrid stroke="#252a3f" strokeDasharray="3 3" />
        <XAxis dataKey={cfg.x_data_key} stroke="#94a3b8" fontSize={11} />
        <YAxis stroke="#94a3b8" fontSize={11} />
        <Tooltip
          contentStyle={{ background: '#11131f', border: '1px solid #252a3f', borderRadius: 8, fontSize: 12 }}
        />
        <Bar dataKey={cfg.y_data_key ?? 'value'} fill={colors[0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}
