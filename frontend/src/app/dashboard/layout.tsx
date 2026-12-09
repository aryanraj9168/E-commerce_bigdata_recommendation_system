'use client'
import { useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { SidebarDock, DASHBOARD_NAV_ITEMS } from '@/components/layout/Sidebar'
import { BrandMark } from '@/components/brand/BrandMark'
import { DashboardShellContext } from './shellContext'
import {
  Menu, X, Search, Activity, Sparkles, Radio, ShieldCheck
} from 'lucide-react'

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const q = searchQuery.trim().toLowerCase()
    if (!q) return
    const match = DASHBOARD_NAV_ITEMS.find((item) => item.label.toLowerCase().includes(q))
    if (match) {
      router.push(match.href)
    } else if (q.startsWith('u0')) {
      router.push(`/dashboard/recommendations?user=${encodeURIComponent(searchQuery.trim().toUpperCase())}`)
    } else {
      router.push('/dashboard/products')
    }
  }

  return (
    <DashboardShellContext.Provider
      value={{ mobileOpen: mobileMenuOpen, openMobileMenu: () => setMobileMenuOpen(true) }}
    >
      <div className="min-h-screen dashboard-canvas text-white flex flex-col">
        {/* Top Full-Width Header Bar (Lighter frosted glass, matching the content area) */}
        <header
          style={{
            background:
              'linear-gradient(180deg, rgba(28, 30, 50, 0.88) 0%, rgba(22, 24, 42, 0.84) 100%)',
            boxShadow:
              'inset 0 1px 0 rgba(255, 255, 255, 0.08), inset 0 -1px 0 rgba(0, 0, 0, 0.3), 0 10px 30px -10px rgba(0, 0, 0, 0.6)',
          }}
          className="h-16 border-b border-white/[0.08] backdrop-blur-2xl backdrop-saturate-150 px-4 sm:px-6 flex items-center justify-between gap-4 sticky top-0 z-40"
        >
          {/* Left: Logo + Mobile Menu Trigger */}
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-expanded={mobileMenuOpen}
              aria-label="Toggle navigation menu"
              className="lg:hidden w-9 h-9 rounded-lg bg-[#26273B] border border-[#2B2B40] flex items-center justify-center text-white"
            >
              {mobileMenuOpen ? <X size={18} aria-hidden="true" /> : <Menu size={18} aria-hidden="true" />}
            </button>

            <Link href="/" className="flex items-center gap-3 group">
              <BrandMark size={32} />
              <span className="hidden sm:inline-block text-sm font-bold text-white tracking-tight group-hover:text-[#009EF7] transition-colors">
                BigData Commerce
              </span>
            </Link>
          </div>

          {/* Center: Pill Search Input ("🔍 Search") */}
          <form onSubmit={handleSearchSubmit} className="flex-1 max-w-md mx-auto">
            <div className="flex items-center gap-2.5 px-4 py-2 rounded-full bg-black/25 shadow-[inset_0_1px_3px_rgba(0,0,0,0.4)] border border-white/[0.08] focus-within:border-[#009EF7] transition-colors">
              <Search size={15} className="text-[#7E8299] flex-shrink-0" aria-hidden="true" />
              <label htmlFor="global-header-search" className="visually-hidden">
                Search dashboard sections, users, or products
              </label>
              <input
                id="global-header-search"
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search"
                className="w-full bg-transparent text-sm text-white placeholder-[#7E8299] focus:outline-none"
              />
            </div>
          </form>

          {/* Right: Meaningful Platform Telemetry & Quick-Access Pills */}
          <div className="flex items-center gap-2 sm:gap-2.5 flex-shrink-0">
            {/* 6/6 Services Online Status Pill */}
            <Link
              href="/dashboard/system"
              title="Inspect System Health (FastAPI, SQLite, Redis, Kafka, HDFS, Spark)"
              className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#1C3238] hover:bg-[#50CD89]/25 border border-[#50CD89]/30 text-[#50CD89] text-xs font-semibold transition-colors"
            >
              <span className="w-2 h-2 rounded-full bg-[#50CD89] animate-pulse" aria-hidden="true" />
              <Activity size={13} aria-hidden="true" />
              <span className="hidden sm:inline">6/6 Services Online</span>
            </Link>

            {/* Data Lake Volume & Veracity Pill */}
            <Link
              href="/dashboard/quality"
              title="View Data Quality & Kaggle Dataset Audit"
              className="hidden md:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#151521] hover:bg-[#26273B] border border-[#2B2B40] text-[#A1A5B7] hover:text-white text-xs font-mono font-medium transition-colors"
            >
              <ShieldCheck size={13} className="text-[#009EF7]" aria-hidden="true" />
              <span>Kaggle Data · 100% Quality</span>
            </Link>

            {/* Real-Time Stream Quick Access */}
            <Link
              href="/dashboard/realtime"
              title="Open Real-Time Kafka & Spark Stream"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#26273B] hover:bg-[#323248] border border-[#2B2B40] text-white text-xs font-semibold transition-colors"
            >
              <Radio size={13} className="text-[#FFC700]" aria-hidden="true" />
              <span className="hidden sm:inline">Live Stream</span>
            </Link>
          </div>
        </header>

        {/* Mobile Drawer */}
        {mobileMenuOpen && (
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Mobile navigation"
            className="lg:hidden fixed inset-0 z-50 bg-black/70 backdrop-blur-xs p-4 flex flex-col justify-center"
          >
            <div className="relative max-w-xs w-full mx-auto max-h-[90vh] overflow-y-auto rounded-xl border border-[#2B2B40]">
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close navigation menu"
                className="absolute top-3 right-3 z-10 w-8 h-8 rounded-lg bg-[#26273B] text-white flex items-center justify-center"
              >
                <X size={16} aria-hidden="true" />
              </button>
              <SidebarDock onNavigate={() => setMobileMenuOpen(false)} />
            </div>
          </div>
        )}

        {/* Body: Left Sidebar + Main Dashboard Canvas */}
        <div className="flex flex-1 min-h-[calc(100vh-4rem)]">
          <div className="hidden lg:block shrink-0">
            <SidebarDock />
          </div>

          <main
            id="main-content"
            className="flex-1 min-w-0 bg-transparent pb-16 overflow-x-hidden"
          >
            <div className="max-w-[1600px] mx-auto">
              {children}
            </div>
          </main>
        </div>
      </div>
    </DashboardShellContext.Provider>
  )
}
