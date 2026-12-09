'use client'
import { Suspense, useEffect, useState } from 'react'
import { useSearchParams } from 'next/navigation'
import Link from 'next/link'
import { recommendationsApi, systemApi } from '@/lib/api'
import { SNAPSHOT, getSnapshotRecommendations } from '@/data/snapshotClient'
import { useLiveOrSnapshot } from '@/lib/useLiveOrSnapshot'
import { formatCurrency } from '@/lib/utils'
import { Card, Badge, Skeleton, EmptyState, Button, ApiOfflinePanel, Takeaway, SourceTag } from '@/components/ui/index'
import { MetricHelp } from '@/components/ui/MetricHelp'
import { PresentationBanner } from '@/components/ui/PresentationBanner'
import { Topbar } from '@/components/layout/Topbar'
import { Sparkles, Star, Search, Brain, Target, Compass, ArrowRight } from 'lucide-react'

const REASONS: Record<string, string> = {
  Electronics: 'Strong affinity with Electronics category',
  'Clothing & Apparel': 'Based on Clothing & Apparel interactions',
  'Books & Education': 'Matches reading & education preferences',
  'Home & Garden': 'Based on Home & Garden activity',
  'Sports & Outdoors': 'Aligned with Sports & Outdoors interests',
  'Beauty & Personal Care': 'Matches Beauty & Personal Care preferences',
  'Toys & Games': 'Based on Toys & Games history',
  'Food & Beverages': 'Matches Food & Beverages preferences',
  Automotive: 'Based on Automotive interactions',
  'Health & Wellness': 'Aligned with Health & Wellness interests',
  'Jewelry & Watches': 'Matches Jewelry & Watches activity',
  'Office Supplies': 'Based on Office Supplies history',
}

function RecommendationsContent() {
  const searchParams = useSearchParams()
  const initialUser = searchParams.get('user') || 'U0000001'

  const [userId, setUserId] = useState(initialUser)
  const [input, setInput] = useState(initialUser)
  const [topK, setTopK] = useState(10)
  const [mode, setMode] = useState<'personal' | 'similar'>('personal')

  useEffect(() => {
    const qUser = searchParams.get('user')
    if (qUser) {
      setUserId(qUser)
      setInput(qUser)
    }
  }, [searchParams])

  const recsQ = useLiveOrSnapshot({
    queryKey: ['recs', mode, userId, topK],
    queryFn: () =>
      (mode === 'personal'
        ? recommendationsApi.get(userId, topK)
        : recommendationsApi.getSimilar(userId, topK)
      ).then((r) => r.data),
    snapshotData: getSnapshotRecommendations(userId, topK),
    enabled: Boolean(userId),
  })

  const modelsQ = useLiveOrSnapshot({
    queryKey: ['system', 'models'],
    queryFn: () => systemApi.models().then((r) => r.data),
    snapshotData: SNAPSHOT.models,
  })

  const recs = recsQ.data
  const als = modelsQ.data?.models?.find((m: { model_type?: string }) => m.model_type?.toUpperCase() === 'ALS')

  const recType = recs?.recommendation_type
  const isALS = recType === 'als'
  const isCollaborative = recType === 'collaborative'
  const isCold = recType === 'popularity'
  const isSegment = recType === 'segment'

  return (
    <div id="tour-recommendations-anchor">
      <Topbar title="Personalized Recommendations" subtitle="Spark MLlib ALS Collaborative Filtering · 8 Weighted Implicit Signals · Cold-Start Popularity" />
      <div className="p-4 sm:p-6 space-y-5">
        <Takeaway tone="info">
          <strong>Main takeaway:</strong> Spark MLlib <strong>ALS</strong> converts 8 weighted implicit signals (view 1.0 → purchase 5.0) into user/product factors (<strong>NDCG@10 = 0.6788</strong>, <strong>MAP@10 = 0.5826</strong>). Active buyers receive live <strong>Collaborative Category Affinity</strong> or <strong>Segment Co-Purchase</strong> rankings, while unseen users automatically receive <strong>Cold-Start Popularity</strong> rankings.
          <MetricHelp metricKey="ALS" label="ALS" variant="link" />
        </Takeaway>

        <PresentationBanner
          usingSnapshot={recsQ.usingSnapshot}
          apiOffline={recsQ.apiOffline}
          onRetry={() => recsQ.refetch()}
        />

        {recsQ.isError && (
          <ApiOfflinePanel
            onRetry={() => recsQ.refetch()}
            requiredServices={['FastAPI (:8000)', 'PostgreSQL / SQLite', 'Redis (:6379)']}
          />
        )}

        {/* ALS Model Header */}
        {als && (
          <Card className="p-4 sm:p-5">
            <div className="flex flex-col lg:flex-row lg:items-center gap-4">
              <div className="flex items-center gap-3.5">
                <div className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 bg-[#7239EA]/10 border border-[#7239EA]/25">
                  <Brain size={18} className="text-[#7239EA]" aria-hidden="true" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-white">
                    {als.model_id} · ALS Collaborative Filtering
                  </p>
                  <p className="text-xs text-[#92929F] mt-0.5">
                    rank={als.rank} · maxIter={als.max_iter} · reg={als.reg_param} · alpha={als.alpha}
                  </p>
                </div>
              </div>

              <div className="lg:ml-auto grid grid-cols-2 sm:grid-cols-4 gap-3">
                {[
                  { label: 'RMSE', key: 'RMSE', v: als.rmse != null ? Number(als.rmse).toFixed(4) : undefined },
                  { label: 'Precision@10', key: 'Precision@K', v: als.precision_at_k != null ? Number(als.precision_at_k).toFixed(4) : undefined },
                  { label: 'MAP@10', key: 'MAP@K', v: als.map_at_k != null ? Number(als.map_at_k).toFixed(4) : undefined },
                  { label: 'NDCG@10', key: 'NDCG@K', v: als.ndcg_at_k != null ? Number(als.ndcg_at_k).toFixed(4) : undefined },
                ].map(({ label, key, v }) => (
                  <div key={label} className="p-2.5 rounded-xl bg-[#1B1B29] border border-[#2B2B40] text-center">
                    <div className="flex items-center justify-center text-xs text-[#7E8299] uppercase tracking-wider">
                      <span>{label}</span>
                      <MetricHelp metricKey={key} />
                    </div>
                    <p className="text-sm font-bold text-[#7239EA] tabular font-mono mt-0.5">{v ?? '—'}</p>
                  </div>
                ))}
              </div>
            </div>
          </Card>
        )}

        {/* User lookup & controls */}
        <Card className="p-4 space-y-3">
          <form
            onSubmit={(e) => {
              e.preventDefault()
              if (input.trim()) setUserId(input.trim())
            }}
            className="flex flex-wrap items-center gap-3"
          >
            <div className="flex items-center gap-2 flex-1 min-w-[220px] px-3 py-2 rounded-xl bg-[#1B1B29] border border-[#2B2B40]">
              <Search size={14} className="text-[#7E8299] flex-shrink-0" aria-hidden="true" />
              <label htmlFor="rec-user-input" className="visually-hidden">User ID</label>
              <input
                id="rec-user-input"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Enter User ID (e.g. U0000001)"
                className="flex-1 bg-transparent text-sm text-white placeholder-[#7E8299] focus:outline-none font-mono"
              />
            </div>

            <div className="flex items-center gap-1 bg-[#1B1B29] p-1 rounded-xl border border-[#2B2B40]" role="group" aria-label="Recommendation mode">
              <button
                type="button"
                aria-pressed={mode === 'personal'}
                onClick={() => setMode('personal')}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                  mode === 'personal' ? 'bg-[#009EF7]/16 text-[#009EF7] border border-[#009EF7]/35' : 'text-[#7E8299] hover:text-white'
                }`}
              >
                ALS / Personal
              </button>
              <button
                type="button"
                aria-pressed={mode === 'similar'}
                onClick={() => setMode('similar')}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                  mode === 'similar' ? 'bg-[#009EF7]/16 text-[#009EF7] border border-[#009EF7]/35' : 'text-[#7E8299] hover:text-white'
                }`}
              >
                Similar Segment
              </button>
            </div>

            <div className="flex items-center gap-1 bg-[#1B1B29] p-1 rounded-xl border border-[#2B2B40]" role="group" aria-label="Top K count">
              {[5, 10, 20].map((k) => (
                <button
                  key={k}
                  type="button"
                  aria-pressed={topK === k}
                  onClick={() => setTopK(k)}
                  className={`px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    topK === k ? 'bg-[#7239EA]/14 text-[#7239EA] border border-[#7239EA]/30' : 'text-[#7E8299] hover:text-white'
                  }`}
                >
                  Top {k}
                </button>
              ))}
            </div>

            <Button type="submit" variant="primary" size="sm">
              <Sparkles size={13} aria-hidden="true" />
              Get Recs
            </Button>
          </form>

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#7E8299]">
            <div className="flex flex-wrap items-center gap-2">
              <span>Active Buyers:</span>
              {['U0000001', 'U0000002', 'U0000003', 'U0000042'].map((uid) => (
                <button
                  key={uid}
                  type="button"
                  onClick={() => {
                    setInput(uid)
                    setUserId(uid)
                  }}
                  className={`px-2 py-0.5 rounded font-mono border transition-colors ${
                    userId === uid
                      ? 'bg-[#009EF7]/14 border-[#009EF7]/35 text-[#009EF7]'
                      : 'bg-[#1B1B29] border-[#2B2B40] text-[#92929F] hover:text-white'
                  }`}
                >
                  {uid}
                </button>
              ))}
              <span className="ml-1">Cold-Start User:</span>
              <button
                type="button"
                onClick={() => {
                  setInput('U0009500')
                  setUserId('U0009500')
                }}
                className={`px-2 py-0.5 rounded font-mono border transition-colors ${
                  userId === 'U0009500'
                    ? 'bg-[#009EF7]/14 border-[#009EF7]/35 text-[#009EF7]'
                    : 'bg-[#1B1B29] border-[#2B2B40] text-[#92929F] hover:text-white'
                }`}
              >
                U0009500
              </button>
            </div>
          </div>
        </Card>

        {/* Strategy & Engine Explanation Banner (Calm, Informative) */}
        {recs && (
          <div className="flex flex-wrap items-center gap-3">
            {isCollaborative && (
              <div className="flex items-center gap-2.5 px-3.5 py-2.5 rounded-xl bg-[#009EF7]/10 border border-[#009EF7]/35">
                <Sparkles size={15} className="text-[#009EF7] flex-shrink-0" aria-hidden="true" />
                <span className="text-xs text-[#009EF7]">
                  <strong>COLLABORATIVE CATEGORY AFFINITY</strong> — Personalized rankings computed live from{' '}
                  <code className="font-mono text-white">{recs.user_id}</code>&apos;s purchase history, category demand, and catalog ratings.
                </span>
              </div>
            )}
            {isCold && (
              <div className="flex items-center gap-2.5 px-3.5 py-2.5 rounded-xl bg-[#009EF7]/10 border border-[#009EF7]/25">
                <Compass size={15} className="text-[#009EF7] flex-shrink-0" aria-hidden="true" />
                <span className="text-xs text-[#009EF7]">
                  <strong>POPULARITY COLD-START ENGINE</strong> — User <code className="font-mono text-white">{recs.user_id}</code> has zero prior purchases; surfacing top catalog items ranked by weighted store conversions.
                </span>
              </div>
            )}
            {isALS && (
              <div className="flex items-center gap-2 px-3.5 py-2 rounded-xl bg-[#7239EA]/10 border border-[#7239EA]/25">
                <Brain size={14} className="text-[#7239EA]" aria-hidden="true" />
                <span className="text-xs text-[#7239EA] font-medium">
                  ALS Matrix Factorization · {recs.model_version}
                </span>
              </div>
            )}
            {isSegment && (
              <div className="flex items-center gap-2 px-3.5 py-2 rounded-xl bg-[#50CD89]/10 border border-[#50CD89]/30">
                <Target size={14} className="text-[#50CD89]" aria-hidden="true" />
                <span className="text-xs text-[#50CD89] font-medium">
                  Segment Peer Co-Purchase · Aggregated from fellow buyers in the same K-Means cluster
                </span>
              </div>
            )}

            <div className="ml-auto flex items-center gap-3 text-xs text-[#92929F]">
              <span>
                {recs.total} items for <code className="font-mono text-white">{recs.user_id}</code>
              </span>
              <Link href="/dashboard/research" className="inline-flex items-center gap-1 text-[#009EF7] hover:underline">
                View 500K ALS CSV Export <ArrowRight size={12} aria-hidden="true" />
              </Link>
            </div>
          </div>
        )}

        {/* Recommendation Grid */}
        {recsQ.isLoading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-3">
            {Array.from({ length: topK }).map((_, i) => (
              <Card key={i} className="p-4 space-y-2">
                <Skeleton className="h-3 w-16" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-3 w-20" />
                <Skeleton className="h-5 w-14" />
              </Card>
            ))}
          </div>
        ) : !recs?.recommendations?.length ? (
          <EmptyState
            icon={<Sparkles size={32} />}
            title="No recommendations available"
            description="Train the ALS model or inspect the verified cold-start snapshot."
          />
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-3">
            {recs.recommendations.map(
              (
                rec: {
                  rank: number
                  score: number
                  product_id: string
                  name?: string
                  category?: string
                  price?: number
                  discount_pct?: number
                  rating_avg?: number
                  reason?: string
                },
                i: number
              ) => (
                <Card
                  key={`${rec.product_id}-${rec.rank}`}
                  hover
                  className="p-4 flex flex-col gap-2.5 animate-fade-up"
                  style={{ animationDelay: `${i * 25}ms` }}
                >
                  <div className="flex items-start justify-between">
                    <span className="text-xs text-[#7E8299] tabular font-mono">#{rec.rank}</span>
                    <span className="text-xs font-mono tabular px-2 py-0.5 rounded bg-[#7239EA]/10 text-[#7239EA] border border-[#7239EA]/25">
                      {(Number(rec.score) || 0).toFixed(2)}
                    </span>
                  </div>
                  <div>
                    <p className="text-xs font-semibold text-white leading-snug line-clamp-2">
                      {rec.name || rec.product_id}
                    </p>
                    <p className="text-xs text-[#7E8299] mt-0.5">{rec.category}</p>
                  </div>
                  <div className="flex items-center justify-between mt-auto pt-2 border-t border-[#2B2B40]">
                    <span className="text-sm font-bold text-white">
                      {rec.price ? formatCurrency(Number(rec.price)) : '—'}
                    </span>
                    {(rec.discount_pct ?? 0) > 0 && (
                      <Badge variant="emerald">-{Math.round(Number(rec.discount_pct))}%</Badge>
                    )}
                  </div>
                  {rec.rating_avg != null && (
                    <div className="flex items-center gap-1">
                      <Star size={11} className="text-[#FFC700] fill-amber-300" aria-hidden="true" />
                      <span className="text-xs text-[#92929F]">{Number(rec.rating_avg).toFixed(1)}</span>
                    </div>
                  )}
                  <p className="text-xs text-[#7E8299] italic leading-snug line-clamp-2">
                    {rec.reason || (rec.category && REASONS[rec.category]) || 'Based on interaction weights'}
                  </p>
                </Card>
              )
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export default function RecommendationsPage() {
  return (
    <Suspense
      fallback={
        <div>
          <Topbar title="Recommendations" subtitle="ALS Collaborative Filtering · Implicit Feedback · Cold-Start Popularity" />
          <div className="p-6">
            <Skeleton className="h-32 w-full" />
          </div>
        </div>
      }
    >
      <RecommendationsContent />
    </Suspense>
  )
}
