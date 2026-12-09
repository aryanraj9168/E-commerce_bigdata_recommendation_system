'use client'
import { RefreshCw, Eye } from 'lucide-react'
import { Button } from './index'

export function PresentationBanner({
  apiOffline,
  onRetry,
}: {
  usingSnapshot?: boolean
  apiOffline?: boolean
  onRetry?: () => void
  showWhenLive?: boolean
}) {
  if (!apiOffline) return null

  return (
    <div
      role="status"
      aria-live="polite"
      className="rounded-xl px-4 py-2.5 bg-[#1B1B29] border border-[#2B2B40] flex flex-wrap items-center justify-between gap-3 text-xs text-[#A1A5B7]"
    >
      <div className="flex items-center gap-2">
        <Eye size={14} className="text-[#FFC700] flex-shrink-0" aria-hidden="true" />
        <span>Showing saved local snapshot (FastAPI :8000 offline).</span>
      </div>
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry}>
          <RefreshCw size={12} aria-hidden="true" />
          Retry
        </Button>
      )}
    </div>
  )
}
