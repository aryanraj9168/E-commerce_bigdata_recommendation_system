'use client'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { useTourStore } from '@/store/tour'
import {
  LayoutGrid, Tag, ShoppingBag, Users, BarChart2, MessageSquare,
  CreditCard, Award, Flame, Gem, Settings, ChevronDown,
  Sparkles, PieChart, Radio, ShieldCheck, GitBranch, Brain,
  Activity, Layers, FlaskConical, Compass, Home, LucideIcon
} from 'lucide-react'

export interface NavItem {
  href: string
  label: string
  icon: LucideIcon
  hasChevron?: boolean
  badge?: string
}

export const DASHBOARD_NAV_ITEMS: NavItem[] = [
  { href: '/dashboard',                 label: 'Dashboard',        icon: LayoutGrid },
  { href: '/dashboard/products',        label: 'Products',         icon: Tag },
  { href: '/dashboard/analytics',       label: 'Orders & Sales',   icon: ShoppingBag },
  { href: '/dashboard/customers',       label: 'Customers',        icon: Users },
  { href: '/dashboard/segments',        label: 'Buyer Segments',   icon: PieChart },
  { href: '/dashboard/recommendations', label: 'Hot Offers (ALS)', icon: Flame },
  { href: '/dashboard/realtime',        label: 'Live Stream',      icon: Radio },
  { href: '/dashboard/models',          label: 'ML Statistics',    icon: BarChart2 },
  { href: '/dashboard/quality',         label: 'Data Quality',     icon: ShieldCheck },
  { href: '/dashboard/pipeline',        label: 'Transactions ETL', icon: CreditCard },
  { href: '/architecture',              label: 'Architecture',     icon: Gem },
  { href: '/dashboard/research',        label: 'Research Lab',     icon: FlaskConical },
  { href: '/dashboard/system',          label: 'Settings & Health',icon: Settings },
]

export const SIDEBAR_GROUPS = [
  {
    label: 'Manage listings',
    items: DASHBOARD_NAV_ITEMS,
  },
]

export function SidebarDock({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname()

  return (
    <aside
      aria-label="Sidebar navigation"
      style={{
        background:
          'radial-gradient(130% 55% at 0% 0%, rgba(0, 158, 247, 0.14) 0%, rgba(255, 255, 255, 0.04) 32%, transparent 68%), linear-gradient(180deg, #0B0C14 0%, #090A11 55%, #07080E 100%)',
        boxShadow:
          'inset -1px 0 0 rgba(255, 255, 255, 0.07), inset 0 1px 0 rgba(255, 255, 255, 0.08), 10px 0 36px -6px rgba(0, 0, 0, 0.78)',
      }}
      className="relative w-full lg:w-[252px] border-r border-white/[0.08] backdrop-blur-2xl px-3.5 py-5 flex flex-col justify-between shrink-0 min-h-[calc(100vh-4rem)] overflow-hidden"
    >
      {/* Subtle Top-Right Glossy Specular Sheen */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-24 -left-24 w-64 h-64 rounded-full opacity-25 blur-3xl"
        style={{ background: 'radial-gradient(circle, rgba(0, 158, 247, 0.45) 0%, transparent 70%)' }}
      />

      <div className="relative z-10">
        <p className="px-3.5 pb-3 text-[11px] font-semibold uppercase tracking-widest text-[#6D728F]">
          Manage listings
        </p>

        <nav aria-label="Dashboard navigation" className="space-y-1.5">
          {DASHBOARD_NAV_ITEMS.map((item) => {
            const exact = item.href === '/dashboard'
            const active = exact ? pathname === item.href : pathname.startsWith(item.href)
            const Icon = item.icon

            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={onNavigate}
                aria-current={active ? 'page' : undefined}
                style={
                  active
                    ? {
                        background:
                          'linear-gradient(135deg, rgba(0, 158, 247, 0.24) 0%, rgba(22, 34, 58, 0.78) 60%, rgba(14, 21, 38, 0.92) 100%)',
                        boxShadow:
                          'inset 0 1px 0 rgba(255, 255, 255, 0.18), 0 6px 18px -4px rgba(0, 158, 247, 0.32)',
                      }
                    : undefined
                }
                className={`group relative flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm transition-all duration-150 ${
                  active
                    ? 'text-white font-semibold border border-[#009EF7]/45'
                    : 'text-[#9CA0B8] hover:text-white border border-transparent hover:border-white/[0.08] hover:bg-white/[0.05] hover:shadow-[inset_0_1px_0_rgba(255,255,255,0.08)] font-medium'
                }`}
              >
                <span className="inline-flex items-center gap-3 min-w-0">
                  <span
                    className={`w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0 transition-all ${
                      active
                        ? 'bg-[#009EF7]/20 text-[#009EF7] shadow-[inset_0_1px_0_rgba(255,255,255,0.22)]'
                        : 'bg-white/[0.03] text-[#7E8299] group-hover:text-[#009EF7] group-hover:bg-white/[0.07]'
                    }`}
                  >
                    <Icon size={16} aria-hidden="true" />
                  </span>
                  <span className="truncate">{item.label}</span>
                </span>

                {active && (
                  <span
                    aria-hidden="true"
                    className="w-1.5 h-1.5 rounded-full bg-[#009EF7] shadow-[0_0_8px_#009EF7]"
                  />
                )}
              </Link>
            )
          })}
        </nav>
      </div>

      {/* Bottom Landing Link */}
      <div className="relative z-10 pt-4 mt-4 border-t border-white/[0.08]">
        <Link
          href="/"
          onClick={onNavigate}
          className="flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs text-[#8E93AD] hover:text-white border border-transparent hover:border-white/[0.08] hover:bg-white/[0.05] hover:shadow-[inset_0_1px_0_rgba(255,255,255,0.08)] transition-all"
        >
          <span className="inline-flex items-center gap-2.5">
            <Home size={14} className="text-[#009EF7]" aria-hidden="true" />
            <span className="font-medium">Home Page</span>
          </span>
        </Link>
      </div>
    </aside>
  )
}
