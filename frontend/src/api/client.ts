import { useAnalysisStore } from '@/store/analysisStore'
import type {
  AgentStatuses,
  BuiltChart,
  DatasetMeta,
  Insight,
  MLResult,
  VizPlan,
} from '@/types'

const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

interface ProgressPayload {
  agents?: AgentStatuses
  meta?: DatasetMeta
  viz_plan?: VizPlan
  charts?: BuiltChart[]
  ml_results?: MLResult[]
  insights?: Insight[]
}

export async function startAnalysis(formData: FormData): Promise<void> {
  const { update, reset } = useAnalysisStore.getState()
  reset()
  update({ status: 'running' })

  let response: Response
  try {
    response = await fetch(`${API_BASE}/api/analyse`, {
      method: 'POST',
      body: formData,
    })
  } catch (err) {
    const msg = err instanceof Error ? err.message : 'Network error'
    update({ status: 'error', error: msg })
    throw err
  }

  if (!response.ok) {
    let detail = 'Analysis failed'
    try {
      const err = await response.json()
      detail = err.detail ?? detail
    } catch {
      /* ignore */
    }
    update({ status: 'error', error: detail })
    throw new Error(detail)
  }

  if (!response.body) {
    update({ status: 'error', error: 'Empty response stream' })
    throw new Error('Empty response stream')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const events = buffer.split('\n\n')
    buffer = events.pop() ?? ''

    for (const block of events) {
      const line = block.split('\n').find((l) => l.startsWith('data: '))
      if (!line) continue

      try {
        const { event, payload } = JSON.parse(line.slice(6)) as {
          event: 'progress' | 'complete' | 'error'
          payload: ProgressPayload & { message?: string }
        }

        if (event === 'progress') {
          const next: Partial<ProgressPayload> = {}
          if (payload.agents) next.agents = payload.agents
          if (payload.meta) next.meta = payload.meta
          if (payload.viz_plan) next.viz_plan = payload.viz_plan
          if (payload.charts) next.charts = payload.charts
          if (payload.ml_results) next.ml_results = payload.ml_results
          if (payload.insights) next.insights = payload.insights
          update(next)
        } else if (event === 'complete') {
          update({ status: 'done' })
        } else if (event === 'error') {
          update({ status: 'error', error: payload.message ?? 'Pipeline error' })
        }
      } catch {
        /* ignore malformed event */
      }
    }
  }
}

export { API_BASE }
