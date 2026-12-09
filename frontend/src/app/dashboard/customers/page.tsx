'use client'
import { useState } from 'react'
import Link from 'next/link'
import { segmentsApi } from '@/lib/api'
import { SNAPSHOT, getSnapshotCustomers } from '@/data/snapshotClient'
import { useLiveOrSnapshot } from '@/lib/useLiveOrSnapshot'
import { formatCurrency, formatNumber, relativeTime } from '@/lib/utils'
import { Card, Badge, EmptyState, Button, DataTableRegion, ApiOfflinePanel, Takeaway } from '@/components/ui/index'
import { Topbar } from '@/components/layout/Topbar'
import { Search, Users, Sparkles } from 'lucide-react'

export default function CustomersPage() {
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')

  const snapshotResult = getSnapshotCustomers({ page, size: 20, search })

  const usersQ = useLiveOrSnapshot({
    queryKey: ['customer-directory', page, search],
    queryFn: () => segmentsApi.directory({ page, size: 20, search }).then((r) => r.data),
    snapshotData: snapshotResult,
  })

  const users = usersQ.data?.items || []
  const total = usersQ.data?.total || 0
  const pages = usersQ.data?.pages || 1

  return (
    <div>
      <Topbar
        title="Customers"
        subtitle="Full 15,001-user directory joined with K-Means behavioral segments & lifetime spend"
      />
      <div className="p-4 sm:p-6 space-y-4">
        <Takeaway tone="info">
          <strong>Main takeaway:</strong> Search and paginate across all <strong>15,001</strong> customer profiles joined with their <strong>K-Means behavioral segment</strong>, region, cumulative spend, purchase frequency, and direct one-click link to personalized ALS recommendations.
        </Takeaway>

        {usersQ.isError && (
          <ApiOfflinePanel
            onRetry={() => usersQ.refetch()}
            requiredServices={['FastAPI (:8000)', 'PostgreSQL / SQLite']}
          />
        )}

        {/* Stats */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <Card className="p-4 text-center">
            <p className="text-xs text-[rgb(var(--text-tertiary))] uppercase tracking-wider mb-1">
              Matching Customer Profiles
            </p>
            <p className="text-2xl font-bold text-white tabular">{formatNumber(total)}</p>
          </Card>
          <Card className="p-4 text-center">
            <p className="text-xs text-[rgb(var(--text-tertiary))] uppercase tracking-wider mb-1">
              K-Means Segmented Profiles
            </p>
            <p className="text-2xl font-bold text-[#009EF7] tabular">
              {formatNumber(SNAPSHOT.meta.counts.customerSegments)}
            </p>
          </Card>
          <Card className="p-4 text-center">
            <p className="text-xs text-[rgb(var(--text-tertiary))] uppercase tracking-wider mb-1">
              Current Page
            </p>
            <p className="text-2xl font-bold text-white tabular">
              {page} / {pages}
            </p>
          </Card>
        </div>

        {/* Search */}
        <Card className="p-3.5">
          <div className="flex items-center gap-2.5">
            <Search size={14} className="text-[#7E8299] flex-shrink-0" aria-hidden="true" />
            <label htmlFor="customer-search" className="visually-hidden">Search customers</label>
            <input
              id="customer-search"
              type="search"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
              className="flex-1 bg-transparent text-sm text-white placeholder-[#7E8299] focus:outline-none"
              placeholder="Search across all 15,001 users by ID (e.g. U0000001), username, region, or segment…"
            />
          </div>
        </Card>

        {/* Table */}
        <Card className="overflow-hidden">
          <div className="px-5 py-3.5 border-b border-[#2B2B40] flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-xs font-semibold text-white">Customer Directory</p>
              <p className="text-xs text-[#7E8299] mt-0.5">
                Click Inspect on any customer row to explore personalized & segment-peer product recommendations
              </p>
            </div>
            <Badge variant={usersQ.isLive ? 'emerald' : 'cyan'}>
              {usersQ.isLive ? 'Live FastAPI (:8000)' : 'Local Dataset'}
            </Badge>
          </div>

          {usersQ.isLoading ? (
            <div className="p-4 space-y-2">
              {Array.from({ length: 8 }).map((_, i) => (
                <div key={i} className="h-10 skeleton rounded" />
              ))}
            </div>
          ) : users.length === 0 ? (
            <EmptyState
              icon={<Users size={28} />}
              title="No customers found"
              description="Try clearing your search filter or ingest customer data via the pipeline."
            />
          ) : (
            <DataTableRegion caption="Customer directory and segment assignments" captionId="customers-table-cap">
              <thead>
                <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                  <th scope="col" className="py-3 px-4 font-semibold">User ID</th>
                  <th scope="col" className="py-3 px-4 font-semibold">Username</th>
                  <th scope="col" className="py-3 px-4 font-semibold">Role</th>
                  <th scope="col" className="py-3 px-4 font-semibold">Region</th>
                  <th scope="col" className="py-3 px-4 font-semibold">Segment</th>
                  <th scope="col" className="py-3 px-4 font-semibold">Purchases</th>
                  <th scope="col" className="py-3 px-4 font-semibold">Total Spend</th>
                  <th scope="col" className="py-3 px-4 font-semibold">Joined</th>
                  <th scope="col" className="py-3 px-4 font-semibold">Recs</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#2B2B40]">
                {users.map(
                  (u: {
                    user_id: string
                    username: string
                    role: string
                    region?: string | null
                    segment_name?: string | null
                    total_purchases?: number
                    total_spend?: number
                    created_at?: string
                  }) => (
                    <tr key={u.user_id} className="hover:bg-white/[0.03] transition-colors">
                      <td className="py-3 px-4 font-mono text-xs text-[#009EF7]">{u.user_id}</td>
                      <td className="py-3 px-4 text-xs text-white font-medium">{u.username}</td>
                      <td className="py-3 px-4">
                        <Badge
                          variant={
                            u.role === 'admin' ? 'amber' : u.role === 'analyst' ? 'cyan' : 'gray'
                          }
                        >
                          {u.role}
                        </Badge>
                      </td>
                      <td className="py-3 px-4 text-xs text-[#92929F]">{u.region || '—'}</td>
                      <td className="py-3 px-4 text-xs text-[#92929F] max-w-[180px] truncate">
                        {u.segment_name || '—'}
                      </td>
                      <td className="py-3 px-4 text-xs tabular text-[#A1A5B7]">
                        {formatNumber(u.total_purchases || 0)}
                      </td>
                      <td className="py-3 px-4 text-xs tabular text-[#50CD89] font-semibold">
                        {formatCurrency(Number(u.total_spend || 0), true)}
                      </td>
                      <td className="py-3 px-4 text-xs text-[#7E8299] whitespace-nowrap">
                        {u.created_at ? relativeTime(u.created_at) : '—'}
                      </td>
                      <td className="py-3 px-4">
                        <Link
                          href={`/dashboard/recommendations?user=${encodeURIComponent(u.user_id)}`}
                          className="inline-flex items-center gap-1 text-xs font-medium text-[#7239EA] hover:text-[#7239EA]"
                        >
                          <Sparkles size={11} aria-hidden="true" />
                          Inspect
                        </Link>
                      </td>
                    </tr>
                  )
                )}
              </tbody>
            </DataTableRegion>
          )}
        </Card>

        {pages > 1 && (
          <div className="flex items-center justify-center gap-2">
            <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
              Previous
            </Button>
            <span className="text-xs text-[#92929F] px-2">
              Page {page} of {pages}
            </span>
            <Button variant="outline" size="sm" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>
              Next
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}
