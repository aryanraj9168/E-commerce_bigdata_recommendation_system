'use client'
import { useEffect, useId, useMemo, useRef, useState } from 'react'
import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { useQuery } from '@tanstack/react-query'
import { BrandMark } from '@/components/brand/BrandMark'
import { Button } from '@/components/ui/index'
import { SIDEBAR_GROUPS } from './Sidebar'
import { streamingApi } from '@/lib/api'
import { METRIC_GLOSSARY } from '@/data/researchTracks'
import {
  LayoutDashboard, Menu, X, Search, Radio, Database, ArrowRight, Compass
} from 'lucide-react'
import { useTourStore } from '@/store/tour'

const PUBLIC_LINKS = [
  { href: '/', label: 'Home' },
  { href: '/dashboard', label: 'Dashboard' },
  { href: '/architecture', label: 'Architecture & 5Vs' },
  { href: '/research', label: 'Research & Data Lab' },
]

export function PublicNavbar() {
  const pathname = usePathname()
  const router = useRouter()
  const drawerRef = useRef<HTMLDialogElement>(null)
  const cmdDialogRef = useRef<HTMLDialogElement>(null)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [query, setQuery] = useState('')
  const cmdTitleId = useId()
  const { startTour } = useTourStore()

  const { data: stream, isError: streamErr } = useQuery({
    queryKey: ['streaming', 'status'],
    queryFn: () => streamingApi.status().then((r) => r.data),
    refetchInterval: 10_000,
    retry: false,
  })

  const apiOnline = !streamErr && stream !== undefined
  const kafkaOk = apiOnline && Boolean(stream?.kafka_connected)
  const eps = stream?.events_per_second ?? 0

  useEffect(() => {
    const dialog = drawerRef.current
    if (!dialog) return
    const onClose = () => setDrawerOpen(false)
    dialog.addEventListener('close', onClose)
    return () => dialog.removeEventListener('close', onClose)
  }, [])

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        if (cmdDialogRef.current?.open) {
          cmdDialogRef.current.close()
        } else {
          setQuery('')
          cmdDialogRef.current?.showModal()
        }
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  const allRoutes = useMemo(
    () =>
      SIDEBAR_GROUPS.flatMap((g) =>
        g.items.map((item) => ({ ...item, group: g.label }))
      ),
    []
  )

  const filteredRoutes = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return allRoutes
    return allRoutes.filter(
      (r) =>
        r.label.toLowerCase().includes(q) ||
        r.group.toLowerCase().includes(q) ||
        r.href.toLowerCase().includes(q)
    )
  }, [allRoutes, query])

  const filteredMetrics = useMemo(() => {
    const q = query.trim().toLowerCase()
    const list = Object.values(METRIC_GLOSSARY)
    if (!q) return list.slice(0, 4)
    return list.filter(
      (m) =>
        m.key.toLowerCase().includes(q) ||
        m.name.toLowerCase().includes(q) ||
        m.description.toLowerCase().includes(q)
    )
  }, [query])

  const openMobileMenu = () => {
    setDrawerOpen(true)
    drawerRef.current?.showModal()
  }

  const closeMobileMenu = () => {
    drawerRef.current?.close()
  }

  const openCommandPalette = () => {
    setQuery('')
    cmdDialogRef.current?.showModal()
  }

  return (
    <>
      {/* Floating Navbar Dock */}
      <div className="sticky top-3 z-40 px-3 sm:px-6 pt-3 pointer-events-none">
        <header className="pointer-events-auto max-w-7xl mx-auto rounded-2xl glass-elevated px-3.5 sm:px-5 h-16 flex items-center justify-between gap-3">
          <Link
            href="/"
            className="flex items-center gap-3 focus-visible:outline-[#009EF7] rounded-xl flex-shrink-0"
          >
            <BrandMark size={34} />
            <div>
              <span className="block text-sm font-bold tracking-tight text-white leading-none">
                BIGDATA COMMERCE
              </span>
              <span className="block text-xs font-mono uppercase tracking-widest text-[#009EF7] mt-1 font-semibold">
                Commerce Pulse Atlas
              </span>
            </div>
          </Link>

          {/* Primary Navigation (single semantic nav tree) */}
          <nav aria-label="Primary" className="hidden lg:flex items-center gap-1">
            {PUBLIC_LINKS.map((link) => {
              const active =
                link.href === '/'
                  ? pathname === '/'
                  : link.href === '/dashboard'
                  ? pathname.startsWith('/dashboard')
                  : pathname.startsWith(link.href)
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  aria-current={active ? 'page' : undefined}
                  className={`relative inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs sm:text-sm font-medium transition-colors whitespace-nowrap ${
                    active
                      ? 'bg-[#009EF7]/14 text-[#009EF7] border border-[#009EF7]/35 font-semibold'
                      : 'text-[#92929F] hover:text-white hover:bg-[#1B1B29] border border-transparent'
                  }`}
                >
                  {active && (
                    <span className="w-1.5 h-1.5 rounded-full bg-[#009EF7]" aria-hidden="true" />
                  )}
                  {link.label}
                </Link>
              )
            })}
          </nav>

          {/* Right Status + Quick Jump + Explore CTA */}
          <div className="flex items-center gap-2 flex-shrink-0">
            {/* Live Status Pill */}
            <div
              className="hidden sm:flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border text-xs"
              style={{
                background: kafkaOk
                  ? 'rgba(52, 211, 153,0.10)'
                  : apiOnline
                  ? 'rgba(52, 211, 153,0.08)'
                  : 'rgba(234, 240, 255,0.04)',
                borderColor: kafkaOk || apiOnline ? 'rgba(52, 211, 153,0.28)' : 'rgba(234, 240, 255,0.14)',
              }}
            >
              {kafkaOk ? (
                <>
                  <span className="live-dot" aria-hidden="true" />
                  <span className="font-semibold text-[#50CD89]">LIVE KAFKA</span>
                  <span className="font-mono text-[#92929F] ml-0.5">{eps.toFixed(0)} ev/s</span>
                </>
              ) : apiOnline ? (
                <>
                  <span className="inline-block w-2 h-2 rounded-full bg-[#50CD89]" aria-hidden="true" />
                  <Database size={12} className="text-[#50CD89]" aria-hidden="true" />
                  <span className="font-semibold text-[#50CD89]">API LIVE</span>
                  <span className="font-mono text-[#7E8299]">:8000</span>
                </>
              ) : (
                <>
                  <Radio size={12} className="text-[#7E8299]" aria-hidden="true" />
                  <span className="text-[#92929F]">Local Cache</span>
                </>
              )}
            </div>

            {/* Quick Jump */}
            <button
              type="button"
              onClick={openCommandPalette}
              aria-label="Quick jump to pages and metrics"
              className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-xl bg-[#1B1B29] hover:bg-[#26273B] border border-[#2B2B40] text-[#92929F] hover:text-white transition-colors"
            >
              <Search size={13} className="text-[#7E8299]" aria-hidden="true" />
              <span className="text-xs">Quick jump…</span>
              <kbd className="text-xs font-mono px-1.5 py-0.5 rounded bg-[#1E1E2D] border border-[#2B2B40] text-[#92929F]">
                Ctrl K
              </kbd>
            </button>

            {!pathname.startsWith('/dashboard') && (
              <Link href="/dashboard" className="hidden md:inline-flex">
                <Button variant="primary" size="sm">
                  <LayoutDashboard size={14} aria-hidden="true" />
                  Explore Dashboard
                </Button>
              </Link>
            )}

            {/* Mobile Menu Trigger */}
            <button
              type="button"
              onClick={openMobileMenu}
              aria-label="Open navigation menu"
              aria-expanded={drawerOpen}
              aria-controls="public-mobile-drawer"
              className="lg:hidden p-2 rounded-xl text-white hover:bg-[#1B1B29] border border-[#2B2B40] bg-[#1E1E2D]/70"
            >
              <Menu size={18} aria-hidden="true" />
            </button>
          </div>
        </header>
      </div>

      {/* Mobile Native Dialog Drawer */}
      <dialog
        id="public-mobile-drawer"
        ref={drawerRef}
        aria-label="Site and dashboard navigation"
        onClick={(e) => {
          if (e.target === drawerRef.current) closeMobileMenu()
        }}
        className="app-dialog m-0 ml-auto h-full max-h-none w-[min(21rem,88dvw)] bg-[#1B1B29] border-l border-[#2B2B40] p-5 text-white"
      >
        <div className="flex items-center justify-between mb-5 pb-3 border-b border-[#2B2B40]">
          <div className="flex items-center gap-2.5">
            <BrandMark size={28} />
            <div>
              <span className="block text-sm font-bold text-white leading-none">BigData Commerce</span>
              <span className="block text-xs font-mono text-[#009EF7] uppercase tracking-wider mt-0.5">Navigation</span>
            </div>
          </div>
          <button
            type="button"
            autoFocus
            onClick={closeMobileMenu}
            aria-label="Close navigation menu"
            className="p-1.5 rounded-lg text-[#7E8299] hover:text-white hover:bg-[#1B1B29]"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        <nav aria-label="Mobile" className="space-y-4 overflow-y-auto max-h-[calc(100dvh-8rem)]">
          <div className="space-y-1">
            {PUBLIC_LINKS.map((link) => {
              const active =
                link.href === '/'
                  ? pathname === '/'
                  : link.href === '/dashboard'
                  ? pathname === '/dashboard'
                  : pathname.startsWith(link.href)
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  onClick={closeMobileMenu}
                  aria-current={active ? 'page' : undefined}
                  className={`block px-3.5 py-2 rounded-xl text-sm font-medium ${
                    active
                      ? 'bg-[#009EF7]/15 text-[#009EF7] border border-[#009EF7]/30 font-semibold'
                      : 'text-white hover:bg-[#1B1B29]'
                  }`}
                >
                  {link.label}
                </Link>
              )
            })}
          </div>

          <div className="pt-3 border-t border-[#2B2B40] space-y-3">
            <p className="px-2 text-xs font-semibold uppercase tracking-widest text-[#7E8299]">
              Dashboard Modules
            </p>
            <div className="space-y-1">
              {allRoutes
                .filter((r) => r.href.startsWith('/dashboard'))
                .map(({ href, label, icon: Icon }) => {
                  const active = pathname === href || (href !== '/dashboard' && pathname.startsWith(href))
                  return (
                    <Link
                      key={href}
                      href={href}
                      onClick={closeMobileMenu}
                      className={`flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium ${
                        active
                          ? 'bg-[#009EF7] text-white font-semibold'
                          : 'text-[#92929F] hover:text-white hover:bg-[#1B1B29]'
                      }`}
                    >
                      <Icon size={14} aria-hidden="true" />
                      <span>{label}</span>
                    </Link>
                  )
                })}
            </div>
          </div>
        </nav>
      </dialog>

      {/* Universal Command Palette Native Modal */}
      <dialog
        ref={cmdDialogRef}
        aria-labelledby={cmdTitleId}
        onClick={(e) => {
          if (e.target === cmdDialogRef.current) cmdDialogRef.current.close()
        }}
        className="app-dialog m-auto max-w-lg w-[calc(100vw-2rem)] rounded-2xl p-0 bg-transparent border-0 text-left"
      >
        <div className="glass-elevated rounded-2xl overflow-hidden border border-[#2B2B40]">
          <div className="flex items-center gap-3 px-4 py-3 border-b border-[#2B2B40] bg-[#1E1E2D]">
            <Search size={16} className="text-[#009EF7] flex-shrink-0" aria-hidden="true" />
            <label htmlFor="cmd-search-input" id={cmdTitleId} className="visually-hidden">
              Search pages and ML metric definitions
            </label>
            <input
              id="cmd-search-input"
              autoFocus
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Jump to page or look up a metric (e.g. NDCG, Segments, Research)…"
              className="flex-1 bg-transparent text-sm text-white placeholder-[#7E8299] focus:outline-none"
            />
            <button
              type="button"
              onClick={() => cmdDialogRef.current?.close()}
              aria-label="Close quick jump"
              className="p-1 rounded-lg text-[#7E8299] hover:text-white hover:bg-[#1B1B29]"
            >
              <X size={16} aria-hidden="true" />
            </button>
          </div>

          <div className="max-h-[60vh] overflow-y-auto p-3 space-y-4 bg-[#1B1B29]">
            <div>
              <p className="px-2 mb-1.5 text-xs font-semibold uppercase tracking-wider text-[#7E8299]">
                Pages & Views
              </p>
              <div className="space-y-1">
                {filteredRoutes.map((route) => {
                  const Icon = route.icon
                  return (
                    <button
                      key={route.href}
                      type="button"
                      onClick={() => {
                        cmdDialogRef.current?.close()
                        router.push(route.href)
                      }}
                      className="w-full flex items-center justify-between px-3 py-2 rounded-xl hover:bg-[#009EF7]/12 text-left transition-colors group"
                    >
                      <div className="flex items-center gap-2.5">
                        <Icon size={15} className="text-[#009EF7]" aria-hidden="true" />
                        <span className="text-xs font-medium text-white">{route.label}</span>
                        <span className="text-xs font-mono text-[#7E8299]">{route.group}</span>
                      </div>
                      <ArrowRight size={13} className="text-[#7E8299] group-hover:text-[#009EF7]" aria-hidden="true" />
                    </button>
                  )
                })}
                {filteredRoutes.length === 0 && (
                  <p className="px-3 py-2 text-xs text-[#7E8299]">No matching routes.</p>
                )}
              </div>
            </div>

            {filteredMetrics.length > 0 && (
              <div>
                <p className="px-2 mb-1.5 text-xs font-semibold uppercase tracking-wider text-[#7E8299]">
                  Metric Definitions
                </p>
                <div className="space-y-1.5">
                  {filteredMetrics.map((m) => (
                    <div
                      key={m.key}
                      className="p-3 rounded-xl bg-[#1E1E2D] border border-[#2B2B40] space-y-1"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-white">
                          {m.name} ({m.key})
                        </span>
                        <span className="text-xs font-mono text-[#50CD89] font-semibold">{m.direction}</span>
                      </div>
                      <p className="text-xs text-[#92929F] leading-relaxed">{m.description}</p>
                      <p className="text-xs font-mono text-[#009EF7]">{m.formula}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </dialog>
    </>
  )
}
