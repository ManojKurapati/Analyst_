import { useAnalysisStore } from '@/store/analysisStore'
import { DropZone } from '@/components/upload/DropZone'
import { UrlInput } from '@/components/upload/UrlInput'
import { DashboardShell } from '@/components/dashboard/DashboardShell'

export function App() {
  const status = useAnalysisStore((s) => s.status)
  const showDashboard = status !== 'idle'

  return (
    <div className="min-h-full">
      <Header />
      <main className="mx-auto w-full max-w-6xl px-6 py-10">
        {showDashboard ? (
          <DashboardShell />
        ) : (
          <Landing />
        )}
      </main>
    </div>
  )
}

function Header() {
  return (
    <header className="border-b border-ink-800 bg-ink-900/80 backdrop-blur">
      <div className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent text-white">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M3 3v18h18" />
              <path d="M7 14l4-4 4 2 5-7" />
            </svg>
          </div>
          <div>
            <h1 className="text-base font-bold text-slate-100">DataPilot</h1>
            <p className="text-[10px] uppercase tracking-wider text-slate-500">
              AI analysis dashboard
            </p>
          </div>
        </div>
      </div>
    </header>
  )
}

function Landing() {
  return (
    <div className="mx-auto max-w-2xl space-y-8">
      <div className="text-center">
        <h2 className="text-3xl font-bold text-slate-100">
          Upload a dataset, get an analysis.
        </h2>
        <p className="mt-3 text-sm text-slate-400">
          Five Claude agents clean, plan, visualise, model, and explain — live.
        </p>
      </div>

      <DropZone />

      <div className="flex items-center gap-3">
        <div className="h-px flex-1 bg-ink-800" />
        <span className="text-xs uppercase tracking-wider text-slate-500">or paste a URL</span>
        <div className="h-px flex-1 bg-ink-800" />
      </div>

      <UrlInput />
    </div>
  )
}
