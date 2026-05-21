import { create } from 'zustand'
import type {
  AgentStatuses,
  BuiltChart,
  DatasetMeta,
  Insight,
  MLResult,
  VizPlan,
} from '@/types'

export type AnalysisStatus = 'idle' | 'running' | 'done' | 'error'

export interface AnalysisState {
  status: AnalysisStatus
  error: string | null
  filename: string | null

  agents: AgentStatuses
  meta: DatasetMeta | null
  viz_plan: VizPlan | null
  charts: BuiltChart[]
  ml_results: MLResult[]
  insights: Insight[]

  update: (partial: Partial<AnalysisState>) => void
  reset: () => void
}

const initialAgents: AgentStatuses = {
  cleaner: 'idle',
  planner: 'idle',
  builder: 'idle',
  ml: 'idle',
  explainer: 'idle',
}

const initialState = {
  status: 'idle' as AnalysisStatus,
  error: null,
  filename: null,
  agents: initialAgents,
  meta: null,
  viz_plan: null,
  charts: [],
  ml_results: [],
  insights: [],
}

export const useAnalysisStore = create<AnalysisState>((set) => ({
  ...initialState,
  update: (partial) =>
    set((state) => ({
      ...state,
      ...partial,
      agents: partial.agents ? { ...state.agents, ...partial.agents } : state.agents,
    })),
  reset: () => set(initialState),
}))
