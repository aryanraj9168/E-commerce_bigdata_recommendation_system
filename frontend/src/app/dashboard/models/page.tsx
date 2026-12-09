'use client'
import Link from 'next/link'
import { systemApi } from '@/lib/api'
import { SNAPSHOT } from '@/data/snapshotClient'
import { useLiveOrSnapshot } from '@/lib/useLiveOrSnapshot'
import { formatNumber, formatDuration, relativeTime } from '@/lib/utils'
import { Card, Badge, Skeleton, EmptyState, Progress, Button, ApiOfflinePanel, Takeaway } from '@/components/ui/index'
import { MetricHelp } from '@/components/ui/MetricHelp'
import { PresentationBanner } from '@/components/ui/PresentationBanner'
import { Topbar } from '@/components/layout/Topbar'
import { Brain, CheckCircle2, Clock, BarChart2, FlaskConical, ArrowRight } from 'lucide-react'

function MetricRow({
  label,
  value,
  color = 'text-white',
  helpKey,
}: {
  label: string
  value: string | number | undefined
  color?: string
  helpKey?: string
}) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-[#2B2B40] last:border-0">
      <div className="flex items-center text-xs text-[#92929F]">
        <span>{label}</span>
        {helpKey && <MetricHelp metricKey={helpKey} label={label} />}
      </div>
      <span className={`text-xs font-mono tabular font-semibold ${color}`}>{value ?? '—'}</span>
    </div>
  )
}

export default function ModelsPage() {
  const modelsQ = useLiveOrSnapshot({
    queryKey: ['system', 'models'],
    queryFn: () => systemApi.models().then((r) => r.data),
    snapshotData: SNAPSHOT.models,
    refetchInterval: 30_000,
  })

  const models = modelsQ.data?.models || []
  const als = models.find((m: { model_type?: string }) => m.model_type?.toUpperCase() === 'ALS')
  const km = models.find((m: { model_type?: string }) => m.model_type?.toUpperCase() === 'KMEANS')

  const kmLabels: Record<string, string> = km?.segment_labels
    ? (() => {
        try {
          return JSON.parse(km.segment_labels)
        } catch {
          return {}
        }
      })()
    : {}
  const kmSizes: Record<string, number> = km?.cluster_sizes
    ? (() => {
        try {
          return JSON.parse(km.cluster_sizes)
        } catch {
          return {}
        }
      })()
    : {}
  const maxSize = Math.max(...Object.values(kmSizes).map(Number), 1)

  return (
    <div>
      <Topbar title="ML Models" subtitle="Spark MLlib Registry · ALS Collaborative Filtering & K-Means Segmentation" />
      <div className="p-4 sm:p-6 space-y-5">
        <Takeaway tone="info">
          <strong>Main takeaway:</strong> The local snapshot registry records two active Spark MLlib models on <code className="font-mono text-white">v1.2.0</code>: <strong>ALS Collaborative Filtering</strong> (<code className="font-mono">als_implicit_tuned_v1</code>, <strong>NDCG@10 = 0.6788</strong>, <strong>RMSE = 0.8124</strong>) and <strong>K-Means Behavioral Clustering</strong> (<code className="font-mono">kmeans_behavioral_tuned_v1</code>, <strong>K = 6</strong>, <strong>Silhouette = 0.4386</strong>). Separate Logistic Regression purchase-intent benchmarks are documented in the Research Lab.
        </Takeaway>

        <PresentationBanner
          usingSnapshot={modelsQ.usingSnapshot}
          apiOffline={modelsQ.apiOffline}
          onRetry={() => modelsQ.refetch()}
        />

        {modelsQ.isError && (
          <ApiOfflinePanel
            onRetry={() => modelsQ.refetch()}
            requiredServices={['FastAPI (:8000)', 'PostgreSQL / SQLite']}
          />
        )}

        {modelsQ.isLoading && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {[0, 1].map((i) => (
              <Card key={i} className="p-6 space-y-3">
                <Skeleton className="h-5 w-40" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4" />
              </Card>
            ))}
          </div>
        )}

        {!modelsQ.isLoading && models.length === 0 && (
          <EmptyState
            icon={<Brain size={32} />}
            title="No models registered"
            description="Train ALS and K-Means models via train_models.py or Makefile commands."
          />
        )}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {/* ALS Card */}
          <Card className="p-5 space-y-5">
            <div className="flex items-center gap-3 pb-4 border-b border-[#2B2B40]">
              <div className="w-10 h-10 rounded-xl flex items-center justify-center bg-[#009EF7]/14 border border-[#009EF7]/35">
                <Brain size={18} className="text-[#009EF7]" aria-hidden="true" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-white">ALS Collaborative Filtering</p>
                <p className="text-xs text-[#7E8299] mt-0.5">
                  Implicit Feedback Matrix Factorization · Dataset: {als?.dataset_version || 'v1.2.0'}
                </p>
              </div>
              {als?.status === 'active' && (
                <Badge variant="emerald">
                  <CheckCircle2 size={12} aria-hidden="true" /> Active
                </Badge>
              )}
            </div>

            {als ? (
              <div className="space-y-4">
                <div>
                  <p className="text-xs text-[#7E8299] uppercase tracking-wider mb-2 font-semibold">
                    Hyperparameters (Selected Record vs Documented Defaults)
                  </p>
                  <div className="grid grid-cols-3 gap-2">
                    {[
                      { l: 'Rank (Doc: 50)', v: als.rank },
                      { l: 'Max Iter (Doc: 20)', v: als.max_iter },
                      { l: 'Reg Param', v: Number(als.reg_param || 0).toFixed(3) },
                      { l: 'Alpha', v: Number(als.alpha || 0).toFixed(1) },
                      { l: 'Training Recs', v: formatNumber(Number(als.training_records || 0), true) },
                      { l: 'Train Time', v: formatDuration(Number(als.training_duration_s || 0)) },
                    ].map(({ l, v }) => (
                      <div key={l} className="rounded-xl p-2.5 text-center bg-[#1B1B29] border border-[#2B2B40]">
                        <p className="text-xs text-[#7E8299] uppercase tracking-wider mb-1">{l}</p>
                        <p className="text-sm font-semibold text-white tabular font-mono">{v}</p>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <p className="text-xs text-[#7E8299] uppercase tracking-wider mb-2 font-semibold">
                    Evaluation Metrics ({modelsQ.usingSnapshot ? 'Recorded Model' : 'Live Registry'})
                  </p>
                  <div>
                    <MetricRow label="RMSE (Root Mean Squared Error)" value={Number(als.rmse || 0).toFixed(4)} color="text-[#FFC700]" helpKey="RMSE" />
                    <MetricRow label={`Precision@${als.top_k || 10}`} value={Number(als.precision_at_k || 0).toFixed(4)} color="text-[#009EF7]" helpKey="Precision@K" />
                    <MetricRow label={`Recall@${als.top_k || 10}`} value={Number(als.recall_at_k || 0).toFixed(4)} color="text-[#50CD89]" helpKey="Recall@K" />
                    <MetricRow label={`MAP@${als.top_k || 10}`} value={Number(als.map_at_k || 0).toFixed(4)} color="text-[#7239EA]" helpKey="MAP@K" />
                    <MetricRow label={`NDCG@${als.top_k || 10}`} value={Number(als.ndcg_at_k || 0).toFixed(4)} color="text-[#50CD89]" helpKey="NDCG@K" />
                  </div>
                </div>

                <div className="flex items-center gap-1.5 text-xs text-[#7E8299]">
                  <Clock size={12} aria-hidden="true" />
                  <span>{als.training_timestamp ? relativeTime(als.training_timestamp) : '—'}</span>
                </div>
              </div>
            ) : (
              <EmptyState title="ALS not registered" description="Run: make train-recommender" />
            )}
          </Card>

          {/* K-Means Card */}
          <Card className="p-5 space-y-5">
            <div className="flex items-center gap-3 pb-4 border-b border-[#2B2B40]">
              <div className="w-10 h-10 rounded-xl flex items-center justify-center bg-[#7239EA]/10 border border-[#7239EA]/25">
                <BarChart2 size={18} className="text-[#7239EA]" aria-hidden="true" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-white">K-Means Customer Segmentation</p>
                <p className="text-xs text-[#7E8299] mt-0.5">
                  StandardScaler + 10-feature Behavioral Clustering · Dataset: {km?.dataset_version || 'v1.2.0'}
                </p>
              </div>
              {km?.status === 'active' && (
                <Badge variant="emerald">
                  <CheckCircle2 size={12} aria-hidden="true" /> Active
                </Badge>
              )}
            </div>

            {km ? (
              <div className="space-y-4">
                <div>
                  <p className="text-xs text-[#7E8299] uppercase tracking-wider mb-2 font-semibold">Parameters & Quality</p>
                  <div className="grid grid-cols-3 gap-2">
                    {[
                      { l: 'K (clusters)', v: km.k },
                      { l: 'Max Iter', v: km.max_iter },
                      { l: 'Customer Recs', v: formatNumber(Number(km.training_records || 0), true) },
                      { l: 'Silhouette', v: Number(km.silhouette_score || 0).toFixed(4), help: 'Silhouette' },
                      { l: 'WSSSE', v: formatNumber(Math.round(Number(km.wssse || 0))), help: 'WSSSE' },
                      { l: 'Train Time', v: formatDuration(Number(km.training_duration_s || 0)) },
                    ].map(({ l, v, help }) => (
                      <div key={l} className="rounded-xl p-2.5 text-center bg-[#1B1B29] border border-[#2B2B40]">
                        <div className="flex items-center justify-center text-xs text-[#7E8299] uppercase tracking-wider mb-1">
                          <span>{l}</span>
                          {help && <MetricHelp metricKey={help} label={l} />}
                        </div>
                        <p className="text-sm font-semibold text-white tabular font-mono">{v}</p>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-xs text-[#92929F] mb-1.5">
                    <span>Cluster Separation (Silhouette)</span>
                    <span className="text-[#7239EA] font-mono">{Number(km.silhouette_score || 0).toFixed(4)}</span>
                  </div>
                  <Progress
                    value={Math.min(Math.max(Number(km.silhouette_score || 0), 0), 1) * 100}
                    color="#7239EA"
                    label="K-Means Silhouette score"
                  />
                </div>

                {Object.keys(kmSizes).length > 0 && (
                  <div className="space-y-2">
                    <p className="text-xs text-[#7E8299] uppercase tracking-wider font-semibold">Cluster Composition</p>
                    {Object.entries(kmSizes).map(([k, size]) => (
                      <div key={k} className="flex items-center gap-2.5">
                        <span className="text-xs font-mono text-[#7E8299] w-6">C{k}</span>
                        <div className="flex-1">
                          <Progress value={(Number(size) / maxSize) * 100} color="#7239EA" label={`Cluster ${k} size`} />
                        </div>
                        <span className="text-xs font-mono tabular text-[#A1A5B7] w-16 text-right">
                          {formatNumber(Number(size))}
                        </span>
                        <span className="text-xs text-[#7E8299] w-36 truncate">{kmLabels[k] || ''}</span>
                      </div>
                    ))}
                  </div>
                )}

                <div className="flex items-center gap-1.5 text-xs text-[#7E8299]">
                  <Clock size={12} aria-hidden="true" />
                  <span>{km.training_timestamp ? relativeTime(km.training_timestamp) : '—'}</span>
                </div>
              </div>
            ) : (
              <EmptyState title="K-Means not registered" description="Run: make train-segmentation" />
            )}
          </Card>
        </div>

        {/* 10 Behavioral Features */}
        <Card className="p-5 space-y-3">
          <p className="text-sm font-semibold text-white">K-Means Standardized Behavioral Feature Vector (10 Dimensions)</p>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
            {[
              'total_spend',
              'purchase_frequency',
              'avg_order_value',
              'recency_days',
              'category_diversity',
              'num_sessions',
              'num_views',
              'num_carts',
              'avg_rating_given',
              'return_rate',
            ].map((f, i) => (
              <div key={f} className="px-3 py-2.5 rounded-xl text-center bg-[#1B1B29] border border-[#2B2B40]">
                <p className="text-xs text-[#7E8299] tabular">Feature {i + 1}</p>
                <p className="text-xs text-[#009EF7] font-mono mt-0.5">{f}</p>
              </div>
            ))}
          </div>
        </Card>

        {/* Cross-link to Track 2 & Track 3 Experiments */}
        <Card className="p-5 border-[#7239EA]/25 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <FlaskConical size={20} className="text-[#7239EA] mt-0.5 flex-shrink-0" aria-hidden="true" />
            <div className="space-y-1">
              <p className="text-sm font-semibold text-white">
                Looking for Logistic Regression Purchase-Intent & 10M CSV Evaluations?
              </p>
              <p className="text-xs text-[#92929F]">
                The Kaggle Online Shoppers Logistic Regression study (87.28% Acc, 0.8920 ROC-AUC), 7-classifier benchmark, and 10M CSV evaluations live in their dedicated isolated Research & Data Lab tracks.
              </p>
            </div>
          </div>
          <Link href="/dashboard/research" className="flex-shrink-0">
            <Button variant="outline" size="sm">
              Open Research & Data Lab <ArrowRight size={13} aria-hidden="true" />
            </Button>
          </Link>
        </Card>
      </div>
    </div>
  )
}
