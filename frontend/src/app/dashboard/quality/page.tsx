'use client'
import { analyticsApi } from '@/lib/api'
import { SNAPSHOT } from '@/data/snapshotClient'
import { useLiveOrSnapshot } from '@/lib/useLiveOrSnapshot'
import { formatNumber, tooltipStyle, axisStyle } from '@/lib/utils'
import { Card, EmptyState, Progress, Skeleton, Badge, ApiOfflinePanel, Takeaway } from '@/components/ui/index'
import { PresentationBanner } from '@/components/ui/PresentationBanner'
import { Topbar } from '@/components/layout/Topbar'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { ShieldCheck, Info } from 'lucide-react'

export default function QualityPage() {
  const qualityQ = useLiveOrSnapshot({
    queryKey: ['analytics', 'quality'],
    queryFn: () => analyticsApi.quality().then((r) => r.data),
    snapshotData: SNAPSHOT.quality,
  })

  const entities = qualityQ.data?.entities || []
  const overall = Number(qualityQ.data?.overall_score ?? 0)
  const tt = tooltipStyle()

  const barData = entities.map((e: { entity: string; quality_score: number }) => ({
    name: e.entity,
    score: Number(e.quality_score || 0),
  }))

  return (
    <div id="tour-quality-anchor">
      <Topbar title="Data Quality & Veracity" subtitle="Veracity dimension of Big Data 5Vs · Spark cleaning audit report" />
      <div className="p-4 sm:p-6 space-y-5">
        <Takeaway tone="positive">
          <strong>Main takeaway:</strong> All <strong>178,464</strong> stored records across 4 entities (150,000 events, 15,000 users, 10,464 transactions, 3,000 products) pass deduplication, schema, timestamp, and price validation with a <strong>100.0% post-cleaning quality score</strong>.
        </Takeaway>

        <PresentationBanner
          usingSnapshot={qualityQ.usingSnapshot}
          apiOffline={qualityQ.apiOffline}
          onRetry={() => qualityQ.refetch()}
        />

        {qualityQ.isError && (
          <ApiOfflinePanel
            onRetry={() => qualityQ.refetch()}
            requiredServices={['FastAPI (:8000)', 'PostgreSQL / SQLite']}
          />
        )}

        {/* Overall Score */}
        <Card className="p-5">
          <div className="flex flex-col sm:flex-row sm:items-center gap-6">
            <div className="text-center sm:w-28 flex-shrink-0">
              <p
                className={`text-4xl font-bold tabular ${
                  overall >= 90 ? 'text-[#50CD89]' : overall >= 70 ? 'text-[#FFC700]' : 'text-[#F1416C]'
                }`}
              >
                {overall.toFixed(1)}%
              </p>
              <p className="text-xs text-[rgb(var(--text-tertiary))] uppercase tracking-wider mt-1">
                Observed Score
              </p>
            </div>
            <div className="hidden sm:block w-px h-14 bg-[#1E1E2D]/12" aria-hidden="true" />
            <div className="grid grid-cols-3 gap-4 flex-1">
              <div className="text-center">
                <p className="text-xs text-[rgb(var(--text-tertiary))] uppercase tracking-wider mb-1">Raw Records</p>
                <p className="text-xl font-bold tabular text-white">
                  {formatNumber(entities.reduce((a: number, e: { raw_count: number }) => a + Number(e.raw_count || 0), 0), true)}
                </p>
              </div>
              <div className="text-center">
                <p className="text-xs text-[rgb(var(--text-tertiary))] uppercase tracking-wider mb-1">Valid</p>
                <p className="text-xl font-bold tabular text-[#50CD89]">
                  {formatNumber(entities.reduce((a: number, e: { valid_count: number }) => a + Number(e.valid_count || 0), 0), true)}
                </p>
              </div>
              <div className="text-center">
                <p className="text-xs text-[rgb(var(--text-tertiary))] uppercase tracking-wider mb-1">Rejected</p>
                <p className="text-xl font-bold tabular text-[#F1416C]">
                  {formatNumber(entities.reduce((a: number, e: { rejected_count: number }) => a + Number(e.rejected_count || 0), 0))}
                </p>
              </div>
            </div>
          </div>
        </Card>

        {barData.length > 0 && (
          <Card className="p-5">
            <p className="text-sm font-semibold text-white mb-4">Quality Score by Entity</p>
            <ResponsiveContainer width="100%" height={175}>
              <BarChart data={barData}>
                <CartesianGrid strokeDasharray="2 4" stroke="rgba(255, 255, 255, 0.06)" />
                <XAxis dataKey="name" {...axisStyle()} />
                <YAxis domain={[0, 100]} {...axisStyle()} tickFormatter={(v) => `${v}%`} />
                <Tooltip {...tt} formatter={(v: number) => [`${Number(v).toFixed(1)}%`, 'Quality Score']} />
                <Bar dataKey="score" radius={[5, 5, 0, 0]} maxBarSize={44}>
                  {barData.map((d: { score: number }, i: number) => (
                    <Cell key={i} fill={d.score >= 90 ? '#50CD89' : d.score >= 70 ? '#FFC700' : '#F1416C'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </Card>
        )}

        {qualityQ.isLoading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <Card key={i} className="p-5 h-40">
                <Skeleton className="h-full" />
              </Card>
            ))}
          </div>
        ) : entities.length === 0 ? (
          <EmptyState icon={<ShieldCheck size={32} />} title="No quality report" description="Run the cleaning pipeline to generate quality metrics." />
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {entities.map(
              (e: {
                entity: string
                quality_score: number
                raw_count: number
                valid_count: number
                rejected_count: number
                duplicates_removed: number
                nulls_filled: number
              }) => {
                const score = Number(e.quality_score || 0)
                const color = score >= 90 ? '#50CD89' : score >= 70 ? '#FFC700' : '#F1416C'
                return (
                  <Card key={e.entity} className="p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-semibold text-white capitalize">{e.entity}</p>
                      <span className="text-sm font-bold tabular" style={{ color }}>
                        {score.toFixed(1)}%
                      </span>
                    </div>
                    <Progress value={score} color={color} label={`${e.entity} quality score`} />
                    <div className="space-y-1.5 pt-1">
                      {[
                        { l: 'Raw', v: formatNumber(Number(e.raw_count || 0)), c: 'text-[#A1A5B7]' },
                        { l: 'Valid', v: formatNumber(Number(e.valid_count || 0)), c: 'text-[#50CD89]' },
                        { l: 'Rejected', v: formatNumber(Number(e.rejected_count || 0)), c: 'text-[#F1416C]' },
                        { l: 'Duplicates', v: formatNumber(Number(e.duplicates_removed || 0)), c: 'text-[#FFC700]' },
                        { l: 'Nulls Filled', v: formatNumber(Number(e.nulls_filled || 0)), c: 'text-[#92929F]' },
                      ].map(({ l, v, c }) => (
                        <div key={l} className="flex justify-between text-xs">
                          <span className="text-[#7E8299]">{l}</span>
                          <span className={`font-mono tabular ${c}`}>{v}</span>
                        </div>
                      ))}
                    </div>
                  </Card>
                )
              }
            )}
          </div>
        )}

        {/* Truthful Veracity Distinction */}
        <Card className="p-5 border-[#009EF7]/25">
          <div className="flex items-start gap-3">
            <Info size={16} className="text-[#009EF7] mt-0.5 flex-shrink-0" aria-hidden="true" />
            <div className="space-y-1.5 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <p className="font-semibold text-white">Veracity — Kaggle Dataset Ingestion &amp; Validated Database State</p>
                <Badge variant="cyan">4th V of Big Data</Badge>
              </div>
              <p className="text-[#92929F] leading-relaxed">
                The real-world Kaggle e-commerce dataset (from <code className="font-mono text-[#009EF7]">csv files/</code>) was ingested and audited through our Apache Spark cleaning pipeline (<code className="font-mono text-[#009EF7]">bigdata/spark/cleaning_job.py</code>) via <code className="font-mono">row_number()</code> deduplication, timestamp formatting, and IQR outlier capping. The persisted serving database (<code className="font-mono">database/ecommerce.db</code>) stores the validated, cleaned records at 100.0% observed quality.
              </p>
            </div>
          </div>
        </Card>
      </div>
    </div>
  )
}
