'use client'
import React from 'react'
import { cn } from '@/lib/utils'
import { RefreshCw, ServerOff, ChevronRight, Info, Lightbulb, Database, AlertTriangle } from 'lucide-react'

/* ── Skeleton ─────────────────────────────────────── */
export function Skeleton({ className }: { className?: string }) {
  return <div className={cn('skeleton', className)} aria-hidden="true" />
}

/* ── Badge ────────────────────────────────────────── */
export type BadgeVariant =
  | 'cyan' | 'blue' | 'indigo' | 'green' | 'emerald' | 'purple' | 'violet' | 'fuchsia'
  | 'orange' | 'amber' | 'rose' | 'pink' | 'red' | 'teal' | 'yellow' | 'gray' | 'default'

const badgeMap: Record<BadgeVariant, string> = {
  emerald: 'bg-[#1C3238] text-[#50CD89] border border-[#50CD89]/20',
  green:   'bg-[#1C3238] text-[#50CD89] border border-[#50CD89]/20',
  teal:    'bg-[#1C3238] text-[#50CD89] border border-[#50CD89]/20',
  cyan:    'bg-[#212E48] text-[#009EF7] border border-[#009EF7]/25',
  blue:    'bg-[#212E48] text-[#009EF7] border border-[#009EF7]/25',
  indigo:  'bg-[#272148] text-[#A855F7] border border-[#A855F7]/25',
  purple:  'bg-[#272148] text-[#A855F7] border border-[#A855F7]/25',
  violet:  'bg-[#272148] text-[#A855F7] border border-[#A855F7]/25',
  fuchsia: 'bg-[#272148] text-[#A855F7] border border-[#A855F7]/25',
  orange:  'bg-[#392F28] text-[#FFC700] border border-[#FFC700]/25',
  amber:   'bg-[#392F28] text-[#FFC700] border border-[#FFC700]/25',
  yellow:  'bg-[#392F28] text-[#FFC700] border border-[#FFC700]/25',
  rose:    'bg-[#3A2434] text-[#F1416C] border border-[#F1416C]/25',
  pink:    'bg-[#3A2434] text-[#F1416C] border border-[#F1416C]/25',
  red:     'bg-[#3A2434] text-[#F1416C] border border-[#F1416C]/25',
  gray:    'bg-[#26273B] text-[#A1A5B7] border border-[#2B2B40]',
  default: 'bg-[#26273B] text-white border border-[#2B2B40]',
}

export function Badge({
  children,
  variant = 'default',
  className,
}: {
  children: React.ReactNode
  variant?: BadgeVariant
  className?: string
}) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-md text-xs font-semibold tracking-tight whitespace-nowrap',
        badgeMap[variant],
        className
      )}
    >
      {children}
    </span>
  )
}

/* ── Button ───────────────────────────────────────── */
type BtnVariant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'outline'
const btnMap: Record<BtnVariant, string> = {
  primary:   'btn-aurora font-semibold border border-transparent',
  secondary: 'bg-[#26273B] hover:bg-[#323248] text-white border border-[#2B2B40]',
  ghost:     'bg-transparent hover:bg-[#26273B] text-[#A1A5B7] hover:text-white border border-transparent',
  danger:    'bg-[#F1416C] hover:bg-[#D9214E] text-white border border-transparent',
  outline:   'bg-[#212E48]/60 border border-[#009EF7]/40 text-[#009EF7] hover:bg-[#212E48] hover:border-[#009EF7] font-semibold',
}

export function Button({
  children,
  variant = 'secondary',
  className,
  disabled,
  onClick,
  type = 'button',
  size = 'md',
  ariaLabel,
  ariaPressed,
}: {
  children: React.ReactNode
  variant?: BtnVariant
  className?: string
  disabled?: boolean
  onClick?: () => void
  type?: 'button' | 'submit' | 'reset'
  size?: 'sm' | 'md' | 'lg'
  ariaLabel?: string
  ariaPressed?: boolean
}) {
  const sizeMap = {
    sm: 'px-3 py-1.5 text-xs min-h-[34px]',
    md: 'px-4 py-2 text-sm min-h-[40px]',
    lg: 'px-5 py-2.5 text-base min-h-[46px]',
  }
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      aria-label={ariaLabel}
      aria-pressed={ariaPressed}
      className={cn(
        'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors duration-150 cursor-pointer disabled:opacity-45 disabled:cursor-not-allowed',
        btnMap[variant],
        sizeMap[size],
        className
      )}
    >
      {children}
    </button>
  )
}

/* ── Card ─────────────────────────────────────────── */
export type CardAccent = 'cyan' | 'emerald' | 'violet' | 'amber' | 'rose' | 'teal' | 'indigo' | 'prism'

const cardAccentClass: Record<CardAccent, string> = {
  cyan:    'card-accent-cyan',
  emerald: 'card-accent-emerald',
  violet:  'card-accent-violet',
  amber:   'card-accent-amber',
  rose:    'card-accent-rose',
  teal:    'card-accent-teal',
  indigo:  'card-accent-indigo',
  prism:   'card-accent-prism',
}

export function Card({
  children,
  className,
  hover = false,
  elevated = false,
  variant,
  accent,
  style,
  onClick,
  as: Tag = 'div',
  ...rest
}: {
  children: React.ReactNode
  className?: string
  hover?: boolean
  elevated?: boolean
  variant?: 'glass' | 'solid'
  accent?: CardAccent
  style?: React.CSSProperties
  onClick?: () => void
  as?: 'div' | 'section' | 'article'
} & Omit<React.HTMLAttributes<HTMLElement>, 'onClick' | 'style' | 'className' | 'children'>) {
  const surface = elevated ? 'glass-elevated' : variant === 'glass' ? 'glass' : 'surface-solid'
  return (
    <Tag
      className={cn(
        surface,
        'rounded-xl overflow-hidden',
        accent && cardAccentClass[accent],
        hover && 'card-interactive',
        onClick && 'cursor-pointer',
        className
      )}
      style={style}
      onClick={onClick}
      {...rest}
    >
      {children}
    </Tag>
  )
}

/* ── Stat ─────────────────────────────────────────── */
export function Stat({ label, value, sub, className }: { label: string; value: string | number; sub?: string; className?: string }) {
  return (
    <div className={cn('space-y-1', className)}>
      <p className="text-xs text-[#7E8299] uppercase tracking-wider font-semibold">{label}</p>
      <p className="text-2xl font-bold text-white num leading-none">{value}</p>
      {sub && <p className="text-xs text-[#A1A5B7]">{sub}</p>}
    </div>
  )
}

/* ── Divider ──────────────────────────────────────── */
export function Divider({ className }: { className?: string }) {
  return <div className={cn('h-px bg-[#2B2B40]', className)} />
}

/* ── Status dot ──────────────────────────────────── */
export function StatusDot({ status }: { status: 'online' | 'offline' | 'degraded' | 'live' | 'idle' }) {
  const map = {
    online:   'bg-[#50CD89]',
    offline:  'bg-[#F1416C]',
    degraded: 'bg-[#FFC700]',
    live:     'live-dot',
    idle:     'bg-[#565674]',
  }
  return <span className={cn('inline-block w-2.5 h-2.5 rounded-full flex-shrink-0', map[status])} aria-hidden="true" />
}

/* ── Empty / error states ─────────────────────────── */
export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: React.ReactNode
  title: string
  description?: string
  action?: React.ReactNode
}) {
  return (
    <div className="flex flex-col items-center justify-center py-12 px-6 text-center gap-3">
      {icon && (
        <div className="w-12 h-12 rounded-xl bg-[#26273B] border border-[#2B2B40] flex items-center justify-center text-[#7E8299] mb-1">
          {icon}
        </div>
      )}
      <p className="text-white font-semibold text-base">{title}</p>
      {description && <p className="text-[#7E8299] text-sm max-w-md leading-relaxed">{description}</p>}
      {action && <div className="mt-1">{action}</div>}
    </div>
  )
}

export function ErrorState({ title = 'Could not load this view', description, onRetry }: { title?: string; description?: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="flex items-start gap-3 rounded-xl border border-[#F1416C]/30 bg-[#3A2434]/60 p-4">
      <AlertTriangle size={18} className="text-[#F1416C] mt-0.5 flex-shrink-0" aria-hidden="true" />
      <div className="flex-1 min-w-0">
        <p className="text-sm font-semibold text-white">{title}</p>
        {description && <p className="text-xs text-[#F1416C] mt-0.5">{description}</p>}
      </div>
      {onRetry && (
        <Button size="sm" variant="secondary" onClick={onRetry}>
          <RefreshCw size={13} aria-hidden="true" /> Retry
        </Button>
      )}
    </div>
  )
}

/* ── API Offline panel ────────────────────────────── */
export function ApiOfflinePanel({
  title = 'Live API unreachable — showing the saved snapshot',
  message = 'Live values come from the FastAPI service at http://localhost:8000/api/v1. Until it responds, this page shows the read-only snapshot exported from database/ecommerce.db.',
  onRetry,
  requiredServices = ['FastAPI (:8000)', 'SQLite / PostgreSQL'],
}: {
  title?: string
  message?: string
  onRetry?: () => void
  requiredServices?: string[]
}) {
  return (
    <div role="status" className="surface-solid rounded-xl p-5 border-[#FFC700]/30">
      <div className="flex flex-col md:flex-row md:items-center gap-4">
        <div className="w-11 h-11 rounded-xl bg-[#392F28] border border-[#FFC700]/30 flex items-center justify-center flex-shrink-0">
          <ServerOff size={20} className="text-[#FFC700]" aria-hidden="true" />
        </div>
        <div className="flex-1 min-w-0 space-y-1.5">
          <div className="flex items-center gap-2 flex-wrap">
            <h3 className="text-base font-semibold text-white">{title}</h3>
            <Badge variant="amber">API offline</Badge>
          </div>
          <p className="text-sm text-[#A1A5B7] leading-relaxed">{message}</p>
          <div className="flex flex-wrap items-center gap-2 pt-1">
            <span className="text-xs text-[#7E8299]">Needed for live data:</span>
            {requiredServices.map((svc) => (
              <span key={svc} className="text-xs num px-2.5 py-0.5 rounded-md bg-[#26273B] border border-[#2B2B40] text-white">
                {svc}
              </span>
            ))}
          </div>
        </div>
        {onRetry && (
          <Button variant="outline" size="sm" onClick={onRetry}>
            <RefreshCw size={14} aria-hidden="true" />
            Retry API
          </Button>
        )}
      </div>
    </div>
  )
}

/* ── Section header (Matches "Sales this month" / "Users from all channels" header in image) ─────── */
export function SectionHeader({
  title,
  description,
  action,
  className,
  id,
}: {
  title: string
  description?: string
  action?: React.ReactNode
  className?: string
  id?: string
  accentColor?: string
}) {
  return (
    <div className={cn('flex flex-wrap items-start justify-between gap-3', className)}>
      <div className="min-w-0">
        <h2 id={id} className="text-base sm:text-lg font-bold text-white tracking-tight">{title}</h2>
        {description && <p className="text-xs sm:text-sm text-[#7E8299] mt-0.5 leading-relaxed">{description}</p>}
      </div>
      {action}
    </div>
  )
}

/* ── Clean Section Heading (ZoneBanner — no heavy lines) ── */
export function ZoneBanner({
  title,
  rightSlot,
  id,
}: {
  number?: string
  badge?: string
  title: string
  subtitle?: string
  accent?: 'cyan' | 'emerald' | 'violet' | 'amber' | 'rose' | 'teal' | 'indigo'
  rightSlot?: React.ReactNode
  id?: string
}) {
  return (
    <div id={id} className="pt-1 flex flex-wrap items-center justify-between gap-3">
      <h2 className="text-base sm:text-lg font-bold text-white tracking-tight">{title}</h2>
      {rightSlot}
    </div>
  )
}

/* ── Progress bar (Matches the green "1,048 to Goal 62%" bar in image) ── */
export function Progress({ value, color = '#50CD89', className, label }: { value: number; color?: string; className?: string; label?: string }) {
  const clamped = Math.min(Math.max(value, 0), 100)
  return (
    <div
      role="progressbar"
      aria-valuenow={Math.round(clamped)}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label={label}
      className={cn('h-2 bg-[#2B2B40] rounded-full overflow-hidden', className)}
    >
      <div
        className="h-full rounded-full transition-all duration-500"
        style={{ width: `${clamped}%`, background: color }}
      />
    </div>
  )
}

/* ── Accessible table wrapper ─────────────────────── */
export function DataTableRegion({
  caption,
  captionId,
  children,
  className,
}: {
  caption: string
  captionId: string
  children: React.ReactNode
  className?: string
}) {
  return (
    <div tabIndex={0} role="region" aria-labelledby={captionId} className={cn('table-scroll-region rounded-lg', className)}>
      <table className="w-full border-collapse text-left text-sm">
        <caption id={captionId} className="visually-hidden">{caption}</caption>
        {children}
      </table>
    </div>
  )
}

/* ── Takeaway / SourceTag / Methodology suppressed to keep UI clean & uncluttered ── */
export function Takeaway(_props: { children?: React.ReactNode; tone?: 'info' | 'positive' | 'attention'; className?: string }) {
  return null
}

export function SourceTag(_props: { source?: string; dataset?: string; className?: string }) {
  return null
}

export function Methodology(_props: { title?: string; children?: React.ReactNode; className?: string; defaultOpen?: boolean }) {
  return null
}

/* ── Explain ─────────────────────────────────────── */
export function Explain({ term, children, className }: { term: string; children: React.ReactNode; className?: string }) {
  return (
    <details className={cn('group inline-block align-middle', className)}>
      <summary className="inline-flex items-center gap-1 text-xs text-[#009EF7] hover:underline">
        <Info size={12} aria-hidden="true" />
        What does {term} mean?
      </summary>
      <div className="mt-2 max-w-md rounded-xl border border-[#2B2B40] bg-[#1B1B29] p-3.5 text-xs text-[#A1A5B7] leading-relaxed shadow-xl">
        {children}
      </div>
    </details>
  )
}
