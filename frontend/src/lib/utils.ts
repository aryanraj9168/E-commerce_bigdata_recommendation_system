import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatCurrency(v: number, compact = false): string {
  if (v == null || isNaN(v)) return '—'
  if (compact) {
    if (Math.abs(v) >= 1_000_000) return `$${(v / 1_000_000).toFixed(2)}M`
    if (Math.abs(v) >= 1_000) return `$${(v / 1_000).toFixed(1)}K`
  }
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(v)
}

export function formatNumber(v: number, compact = false): string {
  if (v == null || isNaN(v)) return '—'
  if (compact) {
    if (Math.abs(v) >= 1_000_000_000) return `${(v / 1_000_000_000).toFixed(2)}B`
    if (Math.abs(v) >= 1_000_000) return `${(v / 1_000_000).toFixed(2)}M`
    if (Math.abs(v) >= 1_000) return `${(v / 1_000).toFixed(1)}K`
  }
  return new Intl.NumberFormat('en-US').format(v)
}

export function formatPercent(v: number, dec = 1): string {
  if (v == null || isNaN(v)) return '—'
  return `${v.toFixed(dec)}%`
}

export function formatDuration(sec: number): string {
  if (!sec && sec !== 0) return '—'
  if (sec === 0) return '0s'
  if (sec < 60) return `${sec.toFixed(1)}s`
  const m = Math.floor(sec / 60)
  const s = Math.round(sec % 60)
  return `${m}m ${s}s`
}

export function relativeTime(iso: string): string {
  const ts = new Date(iso).getTime()
  if (isNaN(ts)) return iso
  const d = Date.now() - ts
  const mins = Math.floor(d / 60_000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins}m ago`
  const hrs = Math.floor(mins / 60)
  if (hrs < 24) return `${hrs}h ago`
  const days = Math.floor(hrs / 24)
  if (days < 30) return `${days}d ago`
  return new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return '—'
  const d = new Date(iso.includes('T') || iso.endsWith('Z') ? iso : iso.replace(' ', 'T'))
  if (isNaN(d.getTime())) return iso
  return d.toLocaleString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}

/* ── Metronic Dark eCommerce Palette ──────────────────────────────── */
export const PALETTE = {
  cyan:    '#009EF7',
  sky:     '#009EF7',
  blue:    '#3E97FF',
  indigo:  '#7239EA',
  violet:  '#7239EA',
  purple:  '#A855F7',
  emerald: '#50CD89',
  green:   '#50CD89',
  teal:    '#50CD89',
  amber:   '#FFC700',
  orange:  '#FFC700',
  pink:    '#F1416C',
  red:     '#F1416C',
  slate:   '#7E8299',
}

export const CHART_COLORS = [
  '#009EF7', '#50CD89', '#7239EA', '#F1416C',
  '#FFC700', '#3E97FF', '#A855F7', '#20D489',
]

export const SEGMENT_COLORS = [
  '#009EF7', '#50CD89', '#7239EA',
  '#FFC700', '#F1416C', '#7E8299',
]

export const EVENT_COLORS: Record<string, string> = {
  view:        '#009EF7',
  click:       '#50CD89',
  search:      '#7239EA',
  wishlist:    '#F1416C',
  cart_add:    '#3E97FF',
  cart_remove: '#7E8299',
  purchase:    '#50CD89',
  review:      '#FFC700',
}

export function tooltipStyle() {
  return {
    contentStyle: {
      background: '#1B1B29',
      border: '1px solid #2B2B40',
      borderRadius: '10px',
      fontSize: '13px',
      color: '#FFFFFF',
      boxShadow: '0 12px 28px -6px rgba(0, 0, 0, 0.65)',
      padding: '10px 14px',
    },
    labelStyle: { color: '#A1A5B7', marginBottom: 4, fontWeight: 600, fontSize: '12.5px' },
    itemStyle:  { color: '#FFFFFF', fontSize: '13px', padding: '2px 0' },
    cursor: { fill: 'rgba(255, 255, 255, 0.03)', stroke: '#2B2B40' },
  }
}

export function axisStyle() {
  return {
    tick:     { fontSize: 12, fill: '#7E8299', fontFamily: 'Inter, Segoe UI, system-ui, sans-serif' },
    axisLine: false as const,
    tickLine: false as const,
  }
}
