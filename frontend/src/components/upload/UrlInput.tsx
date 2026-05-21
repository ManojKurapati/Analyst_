import { useState } from 'react'
import { startAnalysis } from '@/api/client'

export function UrlInput() {
  const [url, setUrl] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!url.trim()) return
    const formData = new FormData()
    formData.append('url', url.trim())
    formData.append('filename', url.split('/').pop() ?? 'remote.csv')
    setBusy(true)
    try {
      await startAnalysis(formData)
    } catch (err) {
      console.error(err)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="flex gap-2">
      <input
        type="url"
        placeholder="https://example.com/data.csv"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        className="flex-1 rounded-lg border border-ink-700 bg-ink-900 px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-accent focus:outline-none focus:ring-1 focus:ring-accent"
      />
      <button
        type="submit"
        disabled={busy || !url.trim()}
        className="rounded-lg bg-accent px-4 py-2.5 text-sm font-medium text-white transition hover:bg-accent/90 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {busy ? 'Loading…' : 'Analyse URL'}
      </button>
    </form>
  )
}
