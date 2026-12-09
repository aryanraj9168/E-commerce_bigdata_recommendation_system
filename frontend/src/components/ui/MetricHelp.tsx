'use client'
import { useEffect, useId, useRef, useState } from 'react'
import { HelpCircle, X } from 'lucide-react'
import { METRIC_GLOSSARY } from '@/data/researchTracks'
import { Badge } from './index'

export function MetricHelp({
  metricKey,
  label,
  variant = 'icon',
}: {
  metricKey: keyof typeof METRIC_GLOSSARY | string
  label?: string
  variant?: 'icon' | 'link'
}) {
  const def = METRIC_GLOSSARY[metricKey]
  const dialogRef = useRef<HTMLDialogElement>(null)
  const [open, setOpen] = useState(false)
  const titleId = useId()

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return

    const onClose = () => setOpen(false)
    dialog.addEventListener('close', onClose)

    let pressedOutside = false
    const isOutside = (e: PointerEvent) => {
      const r = dialog.getBoundingClientRect()
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom
    }
    const onPointerDown = (e: PointerEvent) => {
      pressedOutside = isOutside(e)
    }
    const onPointerUp = (e: PointerEvent) => {
      if (pressedOutside && isOutside(e)) dialog.close()
    }
    if (!('closedBy' in HTMLDialogElement.prototype)) {
      dialog.addEventListener('pointerdown', onPointerDown)
      dialog.addEventListener('pointerup', onPointerUp)
    }

    return () => {
      dialog.removeEventListener('close', onClose)
      dialog.removeEventListener('pointerdown', onPointerDown)
      dialog.removeEventListener('pointerup', onPointerUp)
    }
  }, [])

  if (!def) return null

  const openModal = (e: React.MouseEvent) => {
    e.stopPropagation()
    const dialog = dialogRef.current
    if (!dialog) return
    setOpen(true)
    if (!dialog.open) dialog.showModal()
  }

  const closeModal = () => {
    dialogRef.current?.close()
  }

  return (
    <span className="inline-flex items-center">
      {variant === 'link' ? (
        <button
          type="button"
          onClick={openModal}
          aria-expanded={open}
          className="inline-flex items-center gap-1 text-xs font-semibold text-[#50CD89] hover:text-[#50CD89] underline decoration-dotted underline-offset-2 transition-colors ml-1.5"
        >
          <HelpCircle size={13} aria-hidden="true" />
          <span>What does {label || def.key} mean?</span>
        </button>
      ) : (
        <button
          type="button"
          onClick={openModal}
          aria-label={`Explain ${label || def.name}`}
          aria-expanded={open}
          title={`What does ${def.key} mean?`}
          className="inline-flex items-center justify-center w-5 h-5 rounded-full text-[#7E8299] hover:text-[#50CD89] hover:bg-emerald-500/12 transition-colors ml-1"
        >
          <HelpCircle size={13} aria-hidden="true" />
        </button>
      )}

      <dialog
        ref={dialogRef}
        aria-labelledby={titleId}
        {...({ closedby: 'any' } as Record<string, string>)}
        className="app-dialog m-auto max-w-md w-[calc(100vw-2rem)] rounded-2xl p-0 bg-transparent border-0 text-left"
      >
        <div className="glass-elevated edge-glow rounded-2xl p-5 border border-[#2B2B40] text-white space-y-4 bg-[#1E1E2D]">
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2 mb-1.5">
                <Badge variant="cyan">{def.category}</Badge>
                <Badge variant="emerald">{def.direction}</Badge>
              </div>
              <h3 id={titleId} className="text-base font-bold text-white">
                {def.name} <span className="text-[#50CD89] font-mono text-sm">({def.key})</span>
              </h3>
            </div>
            <button
              type="button"
              onClick={closeModal}
              autoFocus
              aria-label="Close metric explanation"
              className="p-1.5 rounded-lg text-[#7E8299] hover:text-white hover:bg-[#1B1B29] transition-colors"
            >
              <X size={16} aria-hidden="true" />
            </button>
          </div>

          <p className="text-xs sm:text-sm text-[#A1A5B7] leading-relaxed">{def.description}</p>

          <div className="rounded-xl p-3.5 bg-[#1B1B29] border border-[#2B2B40] space-y-1.5">
            <p className="text-xs uppercase tracking-wider text-[#7E8299] font-semibold">Formula &amp; Valid Range</p>
            <p className="text-xs font-mono text-[#50CD89] break-words font-semibold">{def.formula}</p>
            <p className="text-xs text-[#A1A5B7]">
              Range: <span className="font-mono text-white font-medium">{def.range}</span>
            </p>
          </div>
        </div>
      </dialog>
    </span>
  )
}
