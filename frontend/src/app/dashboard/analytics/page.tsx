'use client'
import { analyticsApi } from '@/lib/api'
import { SNAPSHOT } from '@/data/snapshotClient'
import { useLiveOrSnapshot } from '@/lib/useLiveOrSnapshot'
import { formatCurrency, formatNumber, formatPercent, tooltipStyle, axisStyle, CHART_COLORS, PALETTE } from '@/lib/utils'
import {
  Card, EmptyState, SectionHeader, Badge, DataTableRegion,
  ApiOfflinePanel, Takeaway, ZoneBanner, type BadgeVariant, type CardAccent
} from '@/components/ui/index'
import { MetricHelp } from '@/components/ui/MetricHelp'
import { PresentationBanner } from '@/components/ui/PresentationBanner'
import { Topbar } from '@/components/layout/Topbar'
import {
  AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, PieChart, Pie, Cell,
  Line, Legend, ComposedChart
} from 'recharts'

const CATEGORY_BADGE_VARIANTS: BadgeVariant[] = [
  'cyan', 'violet', 'emerald', 'amber', 'rose', 'teal', 'indigo', 'fuchsia',
]

export default function AnalyticsPage() {
  const monthlyQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'monthly'],
    queryFn: () => analyticsApi.monthlyRevenue().then((r) => r.data),
    snapshotData: SNAPSHOT.monthlyRevenue,
  })
  const hourlyQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'hourly'],
    queryFn: () => analyticsApi.hourlyRevenue().then((r) => r.data),
    snapshotData: SNAPSHOT.hourlyRevenue,
  })
  const catsQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'categories'],
    queryFn: () => analyticsApi.categories().then((r) => r.data),
    snapshotData: SNAPSHOT.categories,
  })
  const devicesQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'devices'],
    queryFn: () => analyticsApi.devices().then((r) => r.data),
    snapshotData: SNAPSHOT.devices,
  })
  const regionsQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'regions'],
    queryFn: () => analyticsApi.regions().then((r) => r.data),
    snapshotData: SNAPSHOT.regions,
  })
  const topProdsQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'tp'],
    queryFn: () => analyticsApi.topProducts(15).then((r) => r.data),
    snapshotData: SNAPSHOT.topProducts,
  })
  const trendingQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'trending'],
    queryFn: () => analyticsApi.trendingProducts(10).then((r) => r.data),
    snapshotData: SNAPSHOT.trendingProducts,
  })
  const clvQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'clv'],
    queryFn: () => analyticsApi.clv().then((r) => r.data),
    snapshotData: SNAPSHOT.clv,
  })
  const overviewQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'overview'],
    queryFn: () => analyticsApi.overview().then((r) => r.data),
    snapshotData: SNAPSHOT.overview,
  })
  const paymentsQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'payments'],
    queryFn: () => analyticsApi.payments().then((r) => r.data),
    snapshotData: { data: [] as Array<{ payment_method: string; revenue: number; orders: number; avg_order_value: number }> },
  })
  const referrersQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'referrers'],
    queryFn: () => analyticsApi.referrers().then((r) => r.data),
    snapshotData: { data: [] as Array<{ referrer: string; revenue: number; orders: number; avg_order_value: number }> },
  })
  const discountQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'discount-impact'],
    queryFn: () => analyticsApi.discountImpact().then((r) => r.data),
    snapshotData: { data: [] as Array<{ has_discount: string; orders: number; revenue: number; avg_order_value: number; avg_discount_amount: number }> },
  })

  const kpis: Record<string, number> = {}
  overviewQ.data?.kpis?.forEach((k: { metric_name: string; metric_value: number }) => {
    kpis[k.metric_name] = Number(k.metric_value)
  })

  const monthlyChart = (monthlyQ.data?.data || []).map((d: { period_label: string; revenue: number; orders: number; mom_growth_pct: number }) => ({
    period: d.period_label,
    revenue: Number(d.revenue) || 0,
    orders: Number(d.orders) || 0,
    growth: Number(d.mom_growth_pct) || 0,
  }))
  const hourlyChart = (hourlyQ.data?.data || []).map((d: { hour: number; revenue: number; orders: number }) => ({
    hour: `${d.hour}h`,
    revenue: Number(d.revenue) || 0,
    orders: Number(d.orders) || 0,
  }))
  const catChart = (catsQ.data?.data || []).slice(0, 10).map((d: { category: string; revenue: number; revenue_share_pct: number }) => ({
    name: d.category,
    revenue: Number(d.revenue) || 0,
    share: Number(d.revenue_share_pct) || 0,
  }))
  const devChart = (devicesQ.data?.data || []).map((d: { device: string; orders: number; revenue: number }) => ({
    name: d.device,
    value: Number(d.orders) || 0,
    revenue: Number(d.revenue) || 0,
  }))
  const regChart = (regionsQ.data?.data || []).map((d: { region: string; revenue: number; orders: number; revenue_share_pct: number }) => ({
    name: d.region,
    revenue: Number(d.revenue) || 0,
    orders: Number(d.orders) || 0,
    share: Number(d.revenue_share_pct) || 0,
  }))
  const clvArr = (clvQ.data?.data || []).map(
    (d: { clv_tier: string; customer_count: number; avg_clv: number; total_spend: number; avg_purchases: number }) => ({
      tier: d.clv_tier,
      count: Number(d.customer_count) || 0,
      avg: Number(d.avg_clv) || 0,
      spend: Number(d.total_spend) || 0,
      avgPurchases: Number(d.avg_purchases) || 0,
    })
  )
  const topProdsArr = (topProdsQ.data?.data || []).slice(0, 12)
  const trendingArr = (trendingQ.data?.data || []).slice(0, 8)
  const paymentsArr = (paymentsQ.data?.data || []) as Array<{ payment_method: string; revenue: number; orders: number; avg_order_value: number }>
  const referrersArr = (referrersQ.data?.data || []) as Array<{ referrer: string; revenue: number; orders: number; avg_order_value: number }>
  const discountArr = (discountQ.data?.data || []) as Array<{ has_discount: string; orders: number; revenue: number; avg_order_value: number; avg_discount_amount: number }>

  const peakHour = (hourlyQ.data?.data || []).reduce(
    (best: { hour: number; revenue: number } | null, cur: { hour: number; revenue: number }) =>
      !best || Number(cur.revenue) > Number(best.revenue) ? cur : best,
    null
  )
  const topCat = catChart[0]
  const topReg = regChart[0]
  const noDiscRow = discountArr.find((d) => d.has_discount === 'No')
  const yesDiscRow = discountArr.find((d) => d.has_discount === 'Yes')
  const tt = tooltipStyle()

  return (
    <div>
      <Topbar title="Sales Analytics" subtitle="Spark SQL aggregations · Monthly/Hourly · Attribution · Payments · CLV Tiers" />
      <div className="p-5 sm:p-7 space-y-8">
        <Takeaway tone="positive">
          <strong>Main takeaway:</strong> Pre-aggregated Spark SQL tables show <strong className="text-[#50CD89]">$2.65M</strong> completed revenue across <strong className="text-[#009EF7]">9,176</strong> orders, led by <strong className="text-[#009EF7]">Electronics (39.57%)</strong> and <strong className="text-[#A855F7]">Jewelry &amp; Watches (31.48%)</strong>, with peak transaction velocity during evening hours and <strong className="text-[#FFC700]">88.91%</strong> checkout-session conversion.
        </Takeaway>

        <PresentationBanner
          usingSnapshot={overviewQ.usingSnapshot}
          apiOffline={overviewQ.apiOffline}
          onRetry={() => overviewQ.refetch()}
        />

        {overviewQ.isError && (
          <ApiOfflinePanel
            onRetry={() => overviewQ.refetch()}
            requiredServices={['FastAPI (:8000)', 'PostgreSQL / SQLite', 'Redis (:6379)']}
          />
        )}

        {/* ══════════════════════════════════════════════════════════════════
            ZONE 01 · REVENUE & TEMPORAL CADENCE
            ══════════════════════════════════════════════════════════════════ */}
        <section aria-labelledby="analytics-temporal" className="space-y-4">
          <ZoneBanner
            id="analytics-temporal"
            number="01"
            badge="Revenue & Temporal Cadence"
            title="Executive KPIs, Monthly Seasonality & 24-Hour Intraday Intensity"
            subtitle="Computed via Spark SQL window functions and grouped timestamp aggregations"
            accent="emerald"
          />

          {/* KPI Strip */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
            {[
              { label: 'Total Revenue', value: formatCurrency(kpis['total_revenue'] || 0, true), sub: 'Completed USD orders', color: PALETTE.emerald, accent: 'emerald' as CardAccent },
              { label: 'Total Orders', value: formatNumber(kpis['total_orders'] || 0, true), sub: `Avg ${formatCurrency(kpis['avg_order_value'] || 0)} / order`, color: PALETTE.cyan, accent: 'cyan' as CardAccent },
              { label: 'Conversion Rate', value: formatPercent(kpis['conversion_rate'] || 0), sub: 'Sessions completing purchase', color: PALETTE.violet, accent: 'violet' as CardAccent, help: 'ConversionRate' },
              { label: 'Cart Abandonment', value: formatPercent(kpis['cart_abandonment_rate'] || 0), sub: 'Unfinished checkout carts', color: PALETTE.amber, accent: 'amber' as CardAccent, help: 'CartAbandonment' },
            ].map(({ label, value, sub, color, accent, help }) => (
              <Card key={label} hover accent={accent} className="p-4">
                <div className="flex items-center mb-1.5">
                  <p className="text-xs text-[#A1A5B7] uppercase tracking-wider font-semibold">{label}</p>
                  {help && <MetricHelp metricKey={help} label={label} />}
                </div>
                <p className="text-2xl font-bold tabular" style={{ color }}>
                  {value}
                </p>
                <p className="text-xs text-[#7E8299] mt-1">{sub}</p>
              </Card>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            {/* Monthly Revenue & Orders */}
            <Card accent="cyan" className="lg:col-span-7 p-5">
              <SectionHeader
                title="Monthly Revenue & Orders"
                description="Full 12-month period · Spark SQL window LAG MoM"
                accentColor="#009EF7"
                className="mb-4"
              />
              {monthlyChart.length > 0 ? (
                <ResponsiveContainer width="100%" height={230}>
                  <ComposedChart data={monthlyChart}>
                    <CartesianGrid strokeDasharray="2 4" stroke="rgba(255, 255, 255, 0.06)" />
                    <XAxis dataKey="period" {...axisStyle()} interval={0} angle={-25} textAnchor="end" height={42} />
                    <YAxis yAxisId="l" {...axisStyle()} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}K`} />
                    <YAxis yAxisId="r" orientation="right" {...axisStyle()} />
                    <Tooltip
                      {...tt}
                      formatter={(v: number, n: string) => [n === 'Revenue' ? formatCurrency(Number(v)) : formatNumber(Number(v)), n]}
                    />
                    <Legend wrapperStyle={{ fontSize: 11, color: '#A1A5B7' }} />
                    <Bar yAxisId="l" dataKey="revenue" fill="#009EF7" radius={[5, 5, 0, 0]} fillOpacity={0.88} name="Revenue" />
                    <Line yAxisId="r" type="monotone" dataKey="orders" stroke="#50CD89" strokeWidth={2.2} dot={{ r: 3, fill: '#50CD89' }} name="Orders" />
                  </ComposedChart>
                </ResponsiveContainer>
              ) : (
                <EmptyState title="No monthly data" description="Run the Spark analytics pipeline" />
              )}
            </Card>

            {/* Hourly pattern */}
            <Card accent="violet" className="lg:col-span-5 p-5">
              <SectionHeader
                title="Revenue by Hour (24h UTC)"
                description="24-hour intraday order intensity"
                accentColor="#7239EA"
                className="mb-4"
              />
              {hourlyChart.length > 0 ? (
                <ResponsiveContainer width="100%" height={230}>
                  <AreaChart data={hourlyChart}>
                    <defs>
                      <linearGradient id="hG" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#7239EA" stopOpacity={0.40} />
                        <stop offset="95%" stopColor="#7239EA" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="2 4" stroke="rgba(255, 255, 255, 0.06)" />
                    <XAxis dataKey="hour" {...axisStyle()} interval={3} />
                    <YAxis {...axisStyle()} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}K`} />
                    <Tooltip {...tt} formatter={(v: number) => [formatCurrency(Number(v)), 'Revenue']} />
                    <Area type="monotone" dataKey="revenue" stroke="#7239EA" strokeWidth={2.2} fill="url(#hG)" dot={false} />
                  </AreaChart>
                </ResponsiveContainer>
              ) : (
                <EmptyState title="No hourly data" />
              )}
            </Card>
          </div>
        </section>

        {/* ══════════════════════════════════════════════════════════════════
            ZONE 02 · DEVICES, REGIONS & CLV TIERS
            ══════════════════════════════════════════════════════════════════ */}
        <section aria-labelledby="analytics-cohorts" className="space-y-4">
          <ZoneBanner
            id="analytics-cohorts"
            number="02"
            badge="Devices, Regions & CLV"
            title="Device Split, Regional Performance & Customer Lifetime Value Tiers"
            subtitle="Cross-channel and geographical distribution paired with 4-tier CLV cohorts"
            accent="violet"
          />

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {/* Device Split */}
            <Card accent="teal" className="p-5">
              <SectionHeader
                title="Orders & Revenue by Device"
                description="Mobile, desktop & tablet mix"
                accentColor="#50CD89"
                className="mb-4"
              />
              {devChart.length > 0 ? (
                <div className="space-y-4">
                  <div className="w-full h-[165px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie data={devChart} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={66} innerRadius={32} strokeWidth={0}>
                          {devChart.map((_: unknown, i: number) => (
                            <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip {...tt} formatter={(v: number) => [formatNumber(Number(v)), 'Orders']} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="space-y-2">
                    {devChart.map((d: { name: string; value: number; revenue: number }, i: number) => (
                      <div key={d.name} className="flex items-center gap-2.5 p-2.5 rounded-xl bg-[#1B1B29] border border-[#2B2B40]">
                        <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ background: CHART_COLORS[i] }} />
                        <span className="text-xs text-white capitalize flex-1 font-medium">{d.name}</span>
                        <span className="text-xs font-mono tabular text-[#A1A5B7]">{formatNumber(d.value)} ord</span>
                        <span className="text-xs font-mono tabular text-[#50CD89] font-semibold">{formatCurrency(d.revenue, true)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <EmptyState title="No device data" />
              )}
            </Card>

            {/* Regional Analytics */}
            <Card accent="indigo" className="p-5">
              <SectionHeader
                title="Regional Revenue Breakdown"
                description="Spark SQL GROUP BY region"
                accentColor="#7239EA"
                className="mb-4"
              />
              {regChart.length > 0 ? (
                <ResponsiveContainer width="100%" height={260}>
                  <BarChart data={regChart}>
                    <CartesianGrid strokeDasharray="2 4" stroke="rgba(255, 255, 255, 0.06)" />
                    <XAxis dataKey="name" {...axisStyle()} />
                    <YAxis {...axisStyle()} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}K`} />
                    <Tooltip {...tt} formatter={(v: number) => [formatCurrency(Number(v)), 'Revenue']} />
                    <Bar dataKey="revenue" radius={[6, 6, 0, 0]} maxBarSize={42}>
                      {regChart.map((_: unknown, i: number) => (
                        <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <EmptyState title="No regional data" />
              )}
            </Card>

            {/* CLV Tiers */}
            <Card accent="amber" className="p-5 flex flex-col justify-between space-y-4">
              <div className="flex items-start justify-between gap-2">
                <SectionHeader
                  title="Customer Lifetime Value (CLV)"
                  description="Spend & purchase frequency tiers"
                  accentColor="#FFC700"
                />
                <MetricHelp metricKey="CLV" />
              </div>
              {clvArr.length > 0 ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 auto-rows-fr gap-3.5">
                  {clvArr.map((tier: { tier: string; count: number; avg: number; spend: number; avgPurchases: number }) => {
                    return (
                      <div
                        key={tier.tier}
                        className="p-4 rounded-xl bg-[#1B1B29] border border-[#2B2B40] flex flex-col justify-between space-y-3"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <Badge
                            variant={
                              tier.tier === 'Platinum'
                                ? 'cyan'
                                : tier.tier === 'Gold'
                                ? 'amber'
                                : tier.tier === 'Silver'
                                ? 'violet'
                                : 'rose'
                            }
                          >
                            {tier.tier}
                          </Badge>
                          <span className="text-xs font-mono font-semibold text-[#A1A5B7] whitespace-nowrap">
                            {formatNumber(tier.count)} users
                          </span>
                        </div>

                        <div>
                          <p className="text-[11px] text-[#7E8299]">Average CLV</p>
                          <p className="text-base font-bold font-mono text-white tabular whitespace-nowrap mt-0.5">
                            {formatCurrency(tier.avg)}
                          </p>
                        </div>

                        <div className="pt-2 border-t border-[#2B2B40] space-y-1 text-xs">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-[#7E8299]">Total</span>
                            <span className="text-[#50CD89] font-mono font-semibold whitespace-nowrap">
                              {formatCurrency(tier.spend, true)}
                            </span>
                          </div>
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-[#7E8299]">Avg Orders</span>
                            <span className="text-[#A1A5B7] font-mono whitespace-nowrap">
                              {tier.avgPurchases.toFixed(1)} ord
                            </span>
                          </div>
                        </div>
                      </div>
                    )
                  })}
                </div>
              ) : (
                <EmptyState title="No CLV tier data" />
              )}
            </Card>
          </div>
        </section>

        {/* ══════════════════════════════════════════════════════════════════
            ZONE 03 · CATEGORY DOMINANCE & PRODUCT LEADERBOARD
            ══════════════════════════════════════════════════════════════════ */}
        <section aria-labelledby="analytics-catalog" className="space-y-4">
          <ZoneBanner
            id="analytics-catalog"
            number="03"
            badge="Category & SKU Leaderboard"
            title="Category Revenue Distribution, Trending SKUs & Top 12 Products"
            subtitle="Multi-color category breakdown and broadcast-joined product sales rankings"
            accent="amber"
          />

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <Card accent="emerald" className="lg:col-span-2 p-5">
              <SectionHeader
                title="Revenue by Category"
                description="Computed by Spark SQL GROUP BY across 12 categories"
                accentColor="#50CD89"
                className="mb-4"
              />
              {catChart.length > 0 ? (
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={catChart} layout="vertical">
                    <CartesianGrid strokeDasharray="2 4" stroke="rgba(255, 255, 255, 0.06)" horizontal={false} />
                    <XAxis type="number" {...axisStyle()} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}K`} />
                    <YAxis type="category" dataKey="name" {...axisStyle()} width={150} />
                    <Tooltip {...tt} formatter={(v: number) => [formatCurrency(Number(v)), 'Revenue']} />
                    <Bar dataKey="revenue" radius={[0, 6, 6, 0]} maxBarSize={18}>
                      {catChart.map((_: unknown, i: number) => (
                        <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <EmptyState title="No category data" />
              )}
            </Card>

            <Card accent="rose" className="p-5">
              <SectionHeader
                title="Trending Growth SKUs"
                description="30-day window momentum leaders"
                accentColor="#F472B6"
                className="mb-4"
              />
              {trendingArr.length > 0 ? (
                <div className="space-y-2.5">
                  {trendingArr.map(
                    (t: { product_id: string; name?: string; category?: string; revenue_growth_pct: number; recent_revenue: number }, idx: number) => (
                      <div key={t.product_id} className="flex items-center justify-between gap-2 py-1.5 border-b border-[#2B2B40] last:border-0">
                        <div className="min-w-0">
                          <p className="text-xs font-medium text-white truncate">{t.name || t.product_id}</p>
                          <p className="text-xs text-[#7E8299]">{t.category}</p>
                        </div>
                        <Badge variant={idx % 2 === 0 ? 'emerald' : 'cyan'}>
                          +{Number(t.revenue_growth_pct || 0).toFixed(0)}%
                        </Badge>
                      </div>
                    )
                  )}
                </div>
              ) : (
                <EmptyState title="No trending metrics" />
              )}
            </Card>
          </div>

          {/* Top Products Table */}
          <Card accent="prism" className="p-5 space-y-4">
            <SectionHeader
              title="Top Revenue Products Leaderboard"
              description="By revenue · Spark SQL broadcast join with product catalog metadata"
              accentColor="#FFC700"
              action={<Badge variant="amber">{topProdsArr.length} products shown</Badge>}
            />
            {topProdsArr.length > 0 ? (
              <DataTableRegion caption="Top revenue generating products" captionId="analytics-top-prods">
                <thead>
                  <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                    {['Rank', 'Product', 'Category', 'Unit Price', 'Total Revenue', 'Orders', 'Rating'].map((h) => (
                      <th key={h} scope="col" className="py-2.5 pr-3 font-semibold">
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#2B2B40]">
                  {topProdsArr.map(
                    (
                      p: {
                        product_id: string
                        name?: string
                        category?: string
                        price?: number
                        revenue?: number
                        orders?: number
                        rating_avg?: number
                      },
                      i: number
                    ) => (
                      <tr key={p.product_id}>
                        <td className="py-2.5 pr-3 tabular">
                          <span
                            className={`inline-flex items-center justify-center w-6 h-6 rounded-lg text-xs font-mono font-bold border ${
                              i === 0
                                ? 'bg-amber-400/20 border-amber-500/25 text-[#FFC700]'
                                : i === 1
                                ? 'bg-cyan-400/20 border-cyan-500/25 text-[#009EF7]'
                                : i === 2
                                ? 'bg-violet-400/20 border-violet-500/25 text-[#A855F7]'
                                : 'bg-[#1B1B29] border-[#2B2B40] text-[#A1A5B7]'
                            }`}
                          >
                            {i + 1}
                          </span>
                        </td>
                        <td className="py-2.5 pr-3 text-white font-medium max-w-[220px] truncate">
                          {p.name || p.product_id}{' '}
                          <span className="text-xs font-mono text-[#7E8299] ml-1">({p.product_id})</span>
                        </td>
                        <td className="py-2.5 pr-3">
                          <Badge variant={CATEGORY_BADGE_VARIANTS[i % CATEGORY_BADGE_VARIANTS.length]}>
                            {p.category}
                          </Badge>
                        </td>
                        <td className="py-2.5 pr-3 tabular text-[#A1A5B7] font-mono">
                          {p.price ? formatCurrency(Number(p.price)) : '—'}
                        </td>
                        <td className="py-2.5 pr-3 tabular text-[#50CD89] font-bold font-mono">
                          {formatCurrency(Number(p.revenue || 0), true)}
                        </td>
                        <td className="py-2.5 pr-3 tabular text-[#009EF7] font-mono">
                          {formatNumber(Number(p.orders || 0))}
                        </td>
                        <td className="py-2.5 tabular text-[#FFC700] font-mono">
                          {p.rating_avg ? `★ ${Number(p.rating_avg).toFixed(1)}` : '—'}
                        </td>
                      </tr>
                    )
                  )}
                </tbody>
              </DataTableRegion>
            ) : (
              <EmptyState title="No product data" />
            )}
          </Card>
        </section>

        {/* ══════════════════════════════════════════════════════════════════
            ZONE 04 · PAYMENTS, TRAFFIC ATTRIBUTION & DISCOUNT ELASTICITY
            ══════════════════════════════════════════════════════════════════ */}
        {(paymentsArr.length > 0 || referrersArr.length > 0 || discountArr.length > 0) && (
          <section aria-labelledby="analytics-attrib" className="space-y-4">
            <ZoneBanner
              id="analytics-attrib"
              number="04"
              badge="Checkout & Attribution"
              title="Payment Gateways, Acquisition Referrers & Discount Elasticity"
              subtitle="Live transactional breakdowns computed from ecommerce_transactions"
              accent="cyan"
            />

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              <Card accent="emerald" className="p-5 space-y-3">
                <SectionHeader
                  title="Payment Methods"
                  description="Completed checkout volume by gateway"
                  accentColor="#50CD89"
                />
                <div className="space-y-2">
                  {paymentsArr.map((p, i) => (
                    <div key={p.payment_method} className="flex items-center justify-between gap-2 p-2.5 rounded-xl bg-[#1B1B29] border border-[#2B2B40] text-xs">
                      <div className="flex items-center gap-2 min-w-0">
                        <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ background: CHART_COLORS[i % CHART_COLORS.length] }} />
                        <span className="font-medium text-white capitalize truncate">{p.payment_method.replace(/_/g, ' ')}</span>
                      </div>
                      <div className="flex items-center gap-3 font-mono tabular flex-shrink-0">
                        <span className="text-[#A1A5B7]">{formatNumber(p.orders)} ord</span>
                        <span className="text-[#50CD89] font-semibold">{formatCurrency(p.revenue, true)}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              <Card accent="cyan" className="p-5 space-y-3">
                <SectionHeader
                  title="Traffic Attribution"
                  description="Revenue & order volume by acquisition source"
                  accentColor="#009EF7"
                />
                <div className="space-y-2">
                  {referrersArr.map((r, i) => (
                    <div key={r.referrer} className="flex items-center justify-between gap-2 p-2.5 rounded-xl bg-[#1B1B29] border border-[#2B2B40] text-xs">
                      <div className="flex items-center gap-2 min-w-0">
                        <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ background: CHART_COLORS[(i + 2) % CHART_COLORS.length] }} />
                        <span className="font-medium text-white capitalize truncate">{r.referrer}</span>
                      </div>
                      <div className="flex items-center gap-3 font-mono tabular flex-shrink-0">
                        <span className="text-[#A1A5B7]">AOV {formatCurrency(r.avg_order_value)}</span>
                        <span className="text-[#009EF7] font-semibold">{formatCurrency(r.revenue, true)}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              <Card accent="amber" className="p-5 space-y-3">
                <SectionHeader
                  title="Discount Elasticity"
                  description="Full-price vs promotional basket performance"
                  accentColor="#FFC700"
                />
                <div className="space-y-2.5">
                  {discountArr.map((d) => (
                    <div key={d.has_discount} className="p-3.5 rounded-xl bg-[#1B1B29] border border-[#2B2B40] space-y-1.5">
                      <div className="flex items-center justify-between">
                        <Badge variant={d.has_discount === 'Yes' ? 'amber' : 'emerald'}>
                          {d.has_discount === 'Yes' ? 'Discount Applied' : 'Full Price Order'}
                        </Badge>
                        <span className="text-xs font-mono text-[#A1A5B7]">{formatNumber(d.orders)} orders</span>
                      </div>
                      <div className="flex items-baseline justify-between pt-1">
                        <span className="text-base font-bold text-white tabular">{formatCurrency(d.revenue, true)}</span>
                        <span className="text-xs text-[#A1A5B7] font-mono">
                          AOV {formatCurrency(d.avg_order_value)}
                          {d.has_discount === 'Yes' && d.avg_discount_amount > 0 ? ` · -$${Number(d.avg_discount_amount).toFixed(2)} avg off` : ''}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          </section>
        )}
      </div>
    </div>
  )
}
