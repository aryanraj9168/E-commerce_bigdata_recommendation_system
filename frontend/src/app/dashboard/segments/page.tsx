'use client'
import { useState } from 'react'
import { segmentsApi, systemApi } from '@/lib/api'
import { SNAPSHOT, getSnapshotSegmentCustomers } from '@/data/snapshotClient'
import { useLiveOrSnapshot } from '@/lib/useLiveOrSnapshot'
import { formatCurrency, formatNumber, SEGMENT_COLORS, tooltipStyle, axisStyle } from '@/lib/utils'
import { Card, Badge, Skeleton, EmptyState, SectionHeader, Progress, DataTableRegion, ApiOfflinePanel } from '@/components/ui/index'
import { MetricHelp } from '@/components/ui/MetricHelp'
import { PresentationBanner } from '@/components/ui/PresentationBanner'
import { Topbar } from '@/components/layout/Topbar'
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, CartesianGrid
} from 'recharts'
import { Target, Brain } from 'lucide-react'

export default function SegmentsPage() {
  const [selectedCluster, setSelectedCluster] = useState<number | null>(3)

  const segsQ = useLiveOrSnapshot({
    queryKey: ['segments', 'summary'],
    queryFn: () => segmentsApi.summary().then((r) => r.data),
    snapshotData: SNAPSHOT.segments,
  })
  const distQ = useLiveOrSnapshot({
    queryKey: ['segments', 'dist'],
    queryFn: () => segmentsApi.distribution().then((r) => r.data),
    snapshotData: SNAPSHOT.segmentDistribution,
  })
  const customersQ = useLiveOrSnapshot({
    queryKey: ['segments', 'customers', selectedCluster],
    queryFn: () => segmentsApi.customers(selectedCluster!, 1, 12).then((r) => r.data),
    snapshotData: selectedCluster !== null ? getSnapshotSegmentCustomers(selectedCluster, 1, 12) : { data: [], total: 0 },
    enabled: selectedCluster !== null,
  })
  const modelsQ = useLiveOrSnapshot({
    queryKey: ['system', 'models'],
    queryFn: () => systemApi.models().then((r) => r.data),
    snapshotData: SNAPSHOT.models,
  })

  const km = modelsQ.data?.models?.find((m: { model_type?: string }) => m.model_type?.toUpperCase() === 'KMEANS')
  const segs = segsQ.data?.segments || []
  const dist = (distQ.data?.data || []).map(
    (d: { segment_name: string; cluster_size: number; percentage?: number }, idx: number) => {
      const matched = segs.find((s: { cluster_size: number }) => Number(s.cluster_size) === Number(d.cluster_size))
      const cid = matched ? matched.cluster : idx
      return {
        ...d,
        cluster: cid,
        display_name: `Cluster ${cid}`,
      }
    }
  )
  const tt = tooltipStyle()

  // Clean, proportional BarChart data for Cluster Revenue & Average Order Value
  const clusterBarData = segs.map(
    (
      s: {
        cluster: number
        segment_name?: string
        total_cluster_spend: number
        avg_avg_order_value?: number
        avg_total_spend: number
        cluster_size: number
        color?: string
      },
      i: number
    ) => ({
      clusterLabel: `Cluster ${s.cluster}`,
      fullName: `Cluster ${s.cluster} · ${s.segment_name || 'Segment'}`,
      revenue: Math.round(Number(s.total_cluster_spend) || 0),
      aov: Math.round(Number(s.avg_avg_order_value || s.avg_total_spend) || 0),
      customers: Number(s.cluster_size) || 0,
      color: s.color || SEGMENT_COLORS[i % SEGMENT_COLORS.length],
    })
  )

  return (
    <div id="tour-segments-anchor">
      <Topbar title="Buyer Segments" subtitle="K-Means customer cohorts" />
      <div className="p-5 sm:p-7 space-y-5">
        <PresentationBanner
          usingSnapshot={segsQ.usingSnapshot}
          apiOffline={segsQ.apiOffline}
          onRetry={() => segsQ.refetch()}
        />

        {segsQ.isError && (
          <ApiOfflinePanel
            onRetry={() => segsQ.refetch()}
            requiredServices={['FastAPI (:8000)', 'PostgreSQL / SQLite']}
          />
        )}

        {/* Compact Top KPI Row */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="p-4">
            <p className="text-xs text-[#7E8299]">Segmented Shoppers</p>
            <p className="text-2xl font-bold text-white tabular mt-1">
              {formatNumber(segs.reduce((a: number, s: { cluster_size: number }) => a + Number(s.cluster_size || 0), 0))}
            </p>
          </Card>
          <Card className="p-4">
            <p className="text-xs text-[#7E8299]">Active Clusters</p>
            <p className="text-2xl font-bold text-[#009EF7] tabular mt-1">{segs.length}</p>
          </Card>
          <Card className="p-4">
            <p className="text-xs text-[#7E8299]">Total Segment Revenue</p>
            <p className="text-2xl font-bold text-[#50CD89] tabular mt-1">
              {formatCurrency(
                segs.reduce((a: number, s: { total_cluster_spend: number }) => a + Number(s.total_cluster_spend || 0), 0),
                true
              )}
            </p>
          </Card>
          <Card className="p-4">
            <div className="flex items-center text-xs text-[#7E8299]">
              <span>Silhouette Score</span>
              <MetricHelp metricKey="Silhouette" />
            </div>
            <p className="text-2xl font-bold text-[#A855F7] tabular font-mono mt-1">
              {Number(km?.silhouette_score || 0.4386).toFixed(4)}
            </p>
          </Card>
        </div>

        {segsQ.isLoading && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {Array.from({ length: 6 }).map((_, i) => (
              <Card key={i} className="p-5 space-y-3">
                <Skeleton className="h-4 w-24" />
                <Skeleton className="h-6 w-16" />
                <Skeleton className="h-2 w-full" />
              </Card>
            ))}
          </div>
        )}

        {!segsQ.isLoading && segs.length === 0 && (
          <EmptyState
            icon={<Target size={32} />}
            title="No segments trained"
            description="Run the K-Means segmentation job to cluster customers"
          />
        )}

        {segs.length > 0 && (
          <>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {/* Clean Bar Chart replacing the skewed ScatterChart */}
              <Card className="p-6">
                <SectionHeader
                  title="Revenue by Customer Cluster"
                  description="Total spend contribution across K-Means cohorts"
                  className="mb-4"
                />
                <ResponsiveContainer width="100%" height={240}>
                  <BarChart data={clusterBarData} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#2B2B40" />
                    <XAxis dataKey="clusterLabel" {...axisStyle()} />
                    <YAxis
                      {...axisStyle()}
                      tickFormatter={(v) => `$${(Number(v) / 1000).toFixed(0)}K`}
                    />
                    <Tooltip
                      {...tt}
                      formatter={(val: number) => [formatCurrency(Number(val)), 'Cluster Revenue']}
                    />
                    <Bar dataKey="revenue" radius={[6, 6, 0, 0]} maxBarSize={44}>
                      {clusterBarData.map((d: { color: string }, i: number) => (
                        <Cell key={i} fill={d.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </Card>

              {/* Customer Distribution Donut + Clean Legend */}
              <Card className="p-6">
                <SectionHeader
                  title="Customer Distribution"
                  description="Shopper count per behavioral cluster"
                  className="mb-4"
                />
                <div className="flex flex-col sm:flex-row items-center gap-6">
                  <div className="w-48 h-48 flex-shrink-0">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={dist}
                          dataKey="cluster_size"
                          nameKey="display_name"
                          cx="50%"
                          cy="50%"
                          outerRadius={78}
                          innerRadius={48}
                          strokeWidth={2}
                          stroke="#1E1E2D"
                        >
                          {dist.map((_: unknown, i: number) => (
                            <Cell key={i} fill={SEGMENT_COLORS[i % SEGMENT_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip {...tt} formatter={(v: number) => [formatNumber(Number(v)), 'Customers']} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>

                  <div className="flex-1 w-full space-y-2">
                    {dist.map((d: { display_name: string; cluster_size: number; percentage?: number }, i: number) => (
                      <div key={d.display_name} className="flex items-center justify-between text-xs py-1 border-b border-[#2B2B40]/60 last:border-0">
                        <span className="inline-flex items-center gap-2 text-[#A1A5B7] font-medium">
                          <span
                            className="w-2.5 h-2.5 rounded-full flex-shrink-0"
                            style={{ background: SEGMENT_COLORS[i % SEGMENT_COLORS.length] }}
                          />
                          {d.display_name}
                        </span>
                        <span className="font-mono text-white font-semibold">
                          {formatNumber(d.cluster_size)}{' '}
                          <span className="text-[#7E8299] font-normal">({Number(d.percentage || 0).toFixed(1)}%)</span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </Card>
            </div>

            {/* Clean Segment Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {segs.map(
                (
                  seg: {
                    cluster: number
                    segment_name?: string
                    color?: string
                    cluster_size: number
                    total_cluster_spend: number
                    avg_total_spend: number
                    avg_purchase_frequency: number
                    avg_recency_days: number
                  },
                  i: number
                ) => {
                  const color = seg.color || SEGMENT_COLORS[i % SEGMENT_COLORS.length]
                  const active = selectedCluster === seg.cluster
                  return (
                    <button
                      key={seg.cluster}
                      type="button"
                      aria-pressed={active}
                      onClick={() => setSelectedCluster(active ? null : seg.cluster)}
                      className={`text-left rounded-xl p-5 glass-surface transition-all ${
                        active ? 'border-[#009EF7] bg-[#212E48]/30' : 'hover:border-[#009EF7]/45'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-3 mb-4">
                        <div className="flex items-center gap-3 min-w-0">
                          <div
                            className="w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 text-sm font-bold"
                            style={{ background: `${color}22`, color }}
                          >
                            C{seg.cluster}
                          </div>
                          <p className="text-sm font-bold text-white truncate">
                            {seg.segment_name || `Cluster ${seg.cluster}`}
                          </p>
                        </div>
                        <span className="text-xs font-mono text-[#009EF7] flex-shrink-0">
                          {active ? 'Selected' : 'View'}
                        </span>
                      </div>

                      <div className="grid grid-cols-2 gap-3">
                        {[
                          { l: 'Customers', v: formatNumber(Number(seg.cluster_size || 0)) },
                          { l: 'Revenue', v: formatCurrency(Number(seg.total_cluster_spend || 0), true) },
                          { l: 'Avg Spend', v: formatCurrency(Number(seg.avg_total_spend || 0), true) },
                          { l: 'Avg Orders', v: Number(seg.avg_purchase_frequency || 0).toFixed(1) },
                        ].map(({ l, v }) => (
                          <div key={l} className="p-2.5 rounded-lg bg-[#1B1B29]">
                            <p className="text-xs text-[#7E8299]">{l}</p>
                            <p className="text-sm font-bold text-white tabular mt-0.5">{v}</p>
                          </div>
                        ))}
                      </div>
                    </button>
                  )
                }
              )}
            </div>

            {/* Customer Drill-down */}
            {selectedCluster !== null && customersQ.data && (
              <Card className="p-6 space-y-4">
                <SectionHeader
                  title={`Cluster ${selectedCluster} Customers`}
                  action={<Badge variant="cyan">{customersQ.data.total} customers</Badge>}
                />
                <DataTableRegion caption={`Customers assigned to cluster ${selectedCluster}`} captionId="seg-cust-cap">
                  <thead>
                    <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                      {['User ID', 'Total Spend', 'Orders', 'Avg Order Value', 'Recency', 'Categories', 'Sessions'].map((h) => (
                        <th key={h} scope="col" className="py-2.5 pr-4 font-semibold">
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#2B2B40]">
                    {customersQ.data.data?.map(
                      (c: {
                        user_id: string
                        total_spend: number
                        purchase_frequency: number
                        avg_order_value: number
                        recency_days: number
                        category_diversity: number
                        num_sessions: number
                      }) => (
                        <tr key={c.user_id}>
                          <td className="py-2.5 pr-4 font-mono text-[#009EF7]">{c.user_id}</td>
                          <td className="py-2.5 pr-4 tabular text-white font-semibold">
                            {formatCurrency(Number(c.total_spend || 0), true)}
                          </td>
                          <td className="py-2.5 pr-4 tabular text-[#A1A5B7]">{c.purchase_frequency}</td>
                          <td className="py-2.5 pr-4 tabular text-[#A1A5B7]">
                            {formatCurrency(Number(c.avg_order_value || 0))}
                          </td>
                          <td className="py-2.5 pr-4 tabular text-[#7E8299]">{c.recency_days}d</td>
                          <td className="py-2.5 pr-4 tabular text-[#7E8299]">{c.category_diversity}</td>
                          <td className="py-2.5 pr-4 tabular text-[#7E8299]">{c.num_sessions}</td>
                        </tr>
                      )
                    )}
                  </tbody>
                </DataTableRegion>
              </Card>
            )}
          </>
        )}
      </div>
    </div>
  )
}
