import { useCallback, useRef, useState } from 'react'
import { startAnalysis } from '@/api/client'

const ACCEPTED = ['.csv', '.xlsx', '.xls', '.json']
const ACCEPT_ATTR = ACCEPTED.join(',')

export function DropZone() {
  const [dragOver, setDragOver] = useState(false)
  const [busy, setBusy] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  const submitFile = useCallback(async (file: File) => {
    const ext = '.' + file.name.split('.').pop()?.toLowerCase()
    if (!ACCEPTED.includes(ext)) {
      alert(`Unsupported file type. Use ${ACCEPTED.join(', ')}.`)
      return
    }
    const formData = new FormData()
    formData.append('file', file)
    formData.append('filename', file.name)
    setBusy(true)
    try {
      await startAnalysis(formData)
    } catch (err) {
      console.error(err)
    } finally {
      setBusy(false)
    }
  }, [])

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault()
      setDragOver(false)
      const file = e.dataTransfer.files?.[0]
      if (file) void submitFile(file)
    },
    [submitFile],
  )

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault()
        setDragOver(true)
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={onDrop}
      onClick={() => inputRef.current?.click()}
      className={`group cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition ${
        dragOver
          ? 'border-accent bg-accent/10'
          : 'border-ink-700 bg-ink-900 hover:border-accent/60 hover:bg-ink-800'
      }`}
    >
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPT_ATTR}
        className="hidden"
        onChange={(e) => {
          const file = e.target.files?.[0]
          if (file) void submitFile(file)
        }}
      />
      <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-accent/20 text-accent">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M12 3v12m0 0l-4-4m4 4l4-4M5 21h14" />
        </svg>
      </div>
      <p className="mt-4 text-base font-medium text-slate-100">
        {busy ? 'Uploading…' : 'Drop your dataset here'}
      </p>
      <p className="mt-1 text-sm text-slate-400">
        or click to browse — CSV, XLSX, or JSON, up to 10 MB
      </p>
    </div>
  )
}
