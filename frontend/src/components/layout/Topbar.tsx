'use client'
import Link from 'next/link'

export function Topbar({
  title,
  subtitle,
  action,
}: {
  title: string
  subtitle?: string
  action?: React.ReactNode
  onOpenMobileMenu?: () => void
  mobileMenuExpanded?: boolean
}) {
  return (
    <header className="px-5 sm:px-7 pt-6 pb-2 flex flex-wrap items-center justify-between gap-4">
      <div className="min-w-0">
        <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight leading-tight">
          {title}
        </h1>
        <div className="flex flex-wrap items-center gap-2 text-xs text-[#7E8299] mt-1">
          <Link href="/" className="hover:text-[#A1A5B7] transition-colors">Home</Link>
          <span>-</span>
          <span className="text-[#A1A5B7]">{title}</span>
          {subtitle && (
            <>
              <span className="hidden sm:inline">·</span>
              <span className="hidden sm:inline text-[#7E8299]">{subtitle}</span>
            </>
          )}
        </div>
      </div>

      {action && (
        <div className="flex flex-wrap items-center gap-2.5 flex-shrink-0">
          {action}
        </div>
      )}
    </header>
  )
}
