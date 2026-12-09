'use client'
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import axios from 'axios'
import {
  ResponsiveContainer, BarChart, Bar, LineChart, Line, XAxis, YAxis,
  CartesianGrid, Tooltip, Legend, Cell
} from 'recharts'
import { SNAPSHOT } from '@/data/snapshotClient'
import {
  NOTEBOOK_TRACK,
  SIMULATED_CLASSIFIER_COMPARISON,
  REPORT_10M_TRACK,
  DOCUMENTED_INTERACTION_WEIGHTS,
} from '@/data/researchTracks'
import { formatCurrency, formatNumber, tooltipStyle, axisStyle, CHART_COLORS } from '@/lib/utils'
import { Card, Badge, Button, DataTableRegion, Skeleton, EmptyState } from '@/components/ui/index'
import { MetricHelp } from '@/components/ui/MetricHelp'
import {
  Database, FileSpreadsheet, BookOpen, Search, ChevronLeft,
  ChevronRight, AlertTriangle, CheckCircle2, Layers
} from 'lucide-react'

type TrackTab = 'track1' | 'track2' | 'track3'

const LARGE_CSV_OPTIONS = [
  { file: 'als_customer_recommendations.csv', label: 'ALS Customer Recs (500,000 rows)' },
  { file: 'customer_analytics.csv', label: 'Customer Analytics (999,949 rows)' },
  { file: 'customer_cluster_assignments.csv', label: 'Cluster Assignments (375,606 rows)' },
  { file: 'high_value_customer_predictions.csv', label: 'High-Value Predictions (999,949 rows)' },
  { file: 'product_performance.csv', label: 'Product Performance (249,995 rows)' },
  { file: 'daily_product_demand.csv', label: 'Daily Product Demand (9,471,164 rows)' },
]

export function ResearchDataLab() {
  const [activeTab, setActiveTab] = useState<TrackTab>('track1')
  const [subTrack2, setSubTrack2] = useState<'notebook' | 'classifiers' | 'report10m'>('notebook')
  const [selectedCsv, setSelectedCsv] = useState(LARGE_CSV_OPTIONS[0].file)
  const [csvPage, setCsvPage] = useState(1)
  const [csvSearchInput, setCsvSearchInput] = useState('')
  const [csvSearch, setCsvSearch] = useState('')

  const { data: csvSummaries, isLoading: sumLoading } = useQuery({
    queryKey: ['research-csv-summaries'],
    queryFn: () => axios.get('/api/research?mode=summaries').then((r) => r.data),
    staleTime: 120_000,
  })

  const { data: csvSlice, isLoading: sliceLoading } = useQuery({
    queryKey: ['research-csv-slice', selectedCsv, csvPage, csvSearch],
    queryFn: () =>
      axios
        .get('/api/research', {
          params: { mode: 'slice', file: selectedCsv, page: csvPage, pageSize: 15, search: csvSearch },
        })
        .then((r) => r.data),
    enabled: activeTab === 'track3',
    staleTime: 60_000,
  })

  const tt = tooltipStyle()

  const alsModel = SNAPSHOT.models.models.find((m) => m.model_type === 'ALS')
  const kmModel = SNAPSHOT.models.models.find((m) => m.model_type === 'KMeans')

  const catSummaryRows: Record<string, string>[] = csvSummaries?.summaries?.['category_analytics.csv']?.rows || []
  const regSummaryRows: Record<string, string>[] = csvSummaries?.summaries?.['regional_analytics.csv']?.rows || []
  const segReportRows: Record<string, string>[] = csvSummaries?.summaries?.['customer_segment_report.csv']?.rows || []
  const hvEvalRow: Record<string, string> | undefined = csvSummaries?.summaries?.['high_value_customer_evaluation.csv']?.rows?.[0]
  const kmEvalRow: Record<string, string> | undefined = csvSummaries?.summaries?.['kmeans_evaluation.csv']?.rows?.[0]
  const alsEvalRow: Record<string, string> | undefined = csvSummaries?.summaries?.['als_evaluation_improved.csv']?.rows?.[0]

  const catChartData = catSummaryRows.map((r) => ({
    category: r.category,
    transactions: Number(r.transaction_count),
    revenue: Number(r.recorded_revenue),
  }))

  const regChartData = regSummaryRows.map((r) => ({
    region: r.region,
    transactions: Number(r.transaction_count),
    revenue: Number(r.recorded_revenue),
  }))

  const handleTabKeyDown = (e: React.KeyboardEvent, idx: number) => {
    const order: TrackTab[] = ['track1', 'track2', 'track3']
    if (e.key === 'ArrowRight') {
      e.preventDefault()
      setActiveTab(order[(idx + 1) % order.length])
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault()
      setActiveTab(order[(idx - 1 + order.length) % order.length])
    }
  }

  return (
    <div className="space-y-6">
      {/* Scope & Provenance Guardrail Banner */}
      <Card className="p-4 border-[#009EF7]/30 bg-[#009EF7]/8">
        <div className="flex items-start gap-3">
          <Layers size={18} className="text-[#009EF7] mt-0.5 flex-shrink-0" aria-hidden="true" />
          <div className="space-y-1 text-xs">
            <p className="font-semibold text-white">
              Three Distinct Data & Experiment Tracks (Preserved Without Blending)
            </p>
            <p className="text-[#92929F] leading-relaxed">
              This repository contains three independent experimental tracks produced at different stages. Each tab keeps its exact dataset scale, currency disclosure, and model evaluation isolated to its originating source.
            </p>
          </div>
        </div>
      </Card>

      {/* Accessible Tablist */}
      <div
        role="tablist"
        aria-label="Research and data source tracks"
        className="flex flex-nowrap overflow-x-auto border-b border-[#2B2B40] gap-2 pb-px"
      >
        {[
          { id: 'track1' as TrackTab, label: 'Track 1 · Local Platform Snapshot (150K)', icon: Database },
          { id: 'track2' as TrackTab, label: 'Track 2 · Online Shoppers & Reports', icon: BookOpen },
          { id: 'track3' as TrackTab, label: 'Track 3 · CSV Analysis Exports (10M)', icon: FileSpreadsheet },
        ].map((tab, idx) => {
          const Icon = tab.icon
          const selected = activeTab === tab.id
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              id={`tab-${tab.id}`}
              aria-selected={selected}
              onClick={() => setActiveTab(tab.id)}
              onKeyDown={(e) => handleTabKeyDown(e, idx)}
              className={`relative flex-none inline-flex items-center gap-2 px-4 py-3 text-xs sm:text-sm font-medium whitespace-nowrap transition-colors border-b-2 ${selected
                  ? 'text-[#009EF7] border-[#009EF7]'
                  : 'text-[#7E8299] hover:text-white border-transparent'
                }`}
            >
              <Icon size={15} aria-hidden="true" />
              {tab.label}
            </button>
          )
        })}
      </div>

      {/* ── TRACK 1: LOCAL PLATFORM SNAPSHOT ───────────────────────────── */}
      {activeTab === 'track1' && (
        <div role="tabpanel" aria-labelledby="tab-track1" className="space-y-6 animate-fade-in">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-white">
                Platform SQLite Dataset (<span className="font-mono text-[#009EF7]">{SNAPSHOT.meta.source}</span>)
              </h2>
              <p className="text-xs text-[#92929F] mt-0.5">
                Dataset version <span className="font-mono">{SNAPSHOT.meta.datasetVersion}</span> · Snapshot timestamp{' '}
                <span className="font-mono">{SNAPSHOT.meta.snapshotTimestamp}</span> · Currency explicitly{' '}
                <span className="font-mono text-[#50CD89]">USD</span>
              </p>
            </div>
            <Badge variant="cyan">SQLite Dataset (v1.2.0)</Badge>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
            {[
              { label: 'Events Stored', value: formatNumber(SNAPSHOT.meta.counts.events), sub: 'interactions' },
              { label: 'Generated Users', value: formatNumber(SNAPSHOT.meta.counts.generatedUsers), sub: `${SNAPSHOT.meta.counts.totalUserRows.toLocaleString()} total rows` },
              { label: 'Catalog Products', value: formatNumber(SNAPSHOT.meta.counts.products), sub: '12 categories' },
              { label: 'Segment Assignments', value: formatNumber(SNAPSHOT.meta.counts.customerSegments), sub: 'customer_features v1.2.0' },
              { label: 'Recorded Revenue', value: formatCurrency(2654037.72), sub: '9,176 completed orders' },
            ].map((item) => (
              <Card key={item.label} className="p-4">
                <p className="text-xs uppercase tracking-wider text-[#7E8299] font-medium">{item.label}</p>
                <p className="text-xl font-bold text-white tabular mt-1.5">{item.value}</p>
                <p className="text-xs text-[#7E8299] mt-1">{item.sub}</p>
              </Card>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* Snapshot Model Records */}
            <Card className="p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-white">Saved ML Model Registry (ml_models)</h3>
                <Badge variant="violet">v1.2.0 Snapshot</Badge>
              </div>

              {alsModel && (
                <div className="p-4 rounded-xl bg-[#1B1B29] border border-[#2B2B40] space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-[#009EF7] font-mono">{alsModel.model_id}</span>
                    <Badge variant="emerald">{alsModel.status}</Badge>
                  </div>
                  <p className="text-xs text-[#92929F]">
                    rank={alsModel.rank} · max_iter={alsModel.max_iter} · reg={alsModel.reg_param} · alpha={alsModel.alpha} ·{' '}
                    {formatNumber(alsModel.training_records)} interactions
                  </p>
                  <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 pt-1 text-center">
                    {[
                      { k: 'RMSE', v: Number(alsModel.rmse).toFixed(4) },
                      { k: 'Precision@K', v: Number(alsModel.precision_at_k).toFixed(4), label: 'P@10' },
                      { k: 'Recall@K', v: Number(alsModel.recall_at_k).toFixed(4), label: 'R@10' },
                      { k: 'MAP@K', v: Number(alsModel.map_at_k).toFixed(4), label: 'MAP@10' },
                      { k: 'NDCG@K', v: Number(alsModel.ndcg_at_k).toFixed(4), label: 'NDCG@10' },
                    ].map((m) => (
                      <div key={m.k} className="p-2 rounded-lg bg-[#1B1B29] border border-[#2B2B40]">
                        <div className="flex items-center justify-center text-xs text-[#7E8299]">
                          <span>{m.label || m.k}</span>
                          <MetricHelp metricKey={m.k} />
                        </div>
                        <p className="text-xs font-mono font-bold text-white mt-0.5 tabular">{m.v}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {kmModel && (
                <div className="p-4 rounded-xl bg-[#1B1B29] border border-[#2B2B40] space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-[#7239EA] font-mono">{kmModel.model_id}</span>
                    <Badge variant="emerald">{kmModel.status}</Badge>
                  </div>
                  <p className="text-xs text-[#92929F]">
                    k={kmModel.k} clusters · max_iter={kmModel.max_iter} · {formatNumber(kmModel.training_records)} customer profiles
                  </p>
                  <div className="grid grid-cols-2 gap-2 pt-1 text-center">
                    <div className="p-2 rounded-lg bg-[#1B1B29] border border-[#2B2B40]">
                      <div className="flex items-center justify-center text-xs text-[#7E8299]">
                        <span>Silhouette</span>
                        <MetricHelp metricKey="Silhouette" />
                      </div>
                      <p className="text-xs font-mono font-bold text-[#7239EA] mt-0.5 tabular">
                        {Number(kmModel.silhouette_score).toFixed(4)}
                      </p>
                    </div>
                    <div className="p-2 rounded-lg bg-[#1B1B29] border border-[#2B2B40]">
                      <div className="flex items-center justify-center text-xs text-[#7E8299]">
                        <span>WSSSE</span>
                        <MetricHelp metricKey="WSSSE" />
                      </div>
                      <p className="text-xs font-mono font-bold text-white mt-0.5 tabular">
                        {formatNumber(Math.round(Number(kmModel.wssse)))}
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </Card>

            {/* Snapshot Caveats & Quality Truth */}
            <Card className="p-5 space-y-4">
              <h3 className="text-sm font-semibold text-white">Observed Snapshot State & Notes</h3>
              <div className="space-y-3 text-xs leading-relaxed">
                <div className="p-3.5 rounded-xl bg-[#50CD89]/8 border border-[#50CD89]/20 flex items-start gap-2.5">
                  <CheckCircle2 size={15} className="text-[#50CD89] mt-0.5 flex-shrink-0" aria-hidden="true" />
                  <div>
                    <p className="font-semibold text-[#50CD89]">Data Quality Observation (100% Stored)</p>
                    <p className="text-[#92929F] mt-0.5">
                      While <code className="font-mono text-[#009EF7]">generate_data.py</code> injects ~3% dirty records during raw generation to demonstrate cleaning, the persisted <code className="font-mono text-[#009EF7]">data_quality_reports</code> rows in <code className="font-mono">ecommerce.db</code> reflect the post-clean snapshot with 100.0% quality (0 rejected across 15K users, 3K products, 150K events, 10,464 transactions).
                    </p>
                  </div>
                </div>

                <div className="p-3.5 rounded-xl bg-[#FFC700]/8 border border-[#FFC700]/20 flex items-start gap-2.5">
                  <AlertTriangle size={15} className="text-[#FFC700] mt-0.5 flex-shrink-0" aria-hidden="true" />
                  <div>
                    <p className="font-semibold text-[#FFC700]">Cold-Start Recommendations State</p>
                    <p className="text-[#92929F] mt-0.5">
                      In the local snapshot database, <code className="font-mono">recommendations</code> holds{' '}
                      <strong className="text-white">0 rows</strong> while <code className="font-mono">cold_start_recommendations</code> holds{' '}
                      <strong className="text-white">100 rows</strong>. Accordingly, querying recommendations on this snapshot triggers popularity cold-start fallback. (500,000 personalized ALS rows exist separately in Track 3&apos;s <code className="font-mono">als_customer_recommendations.csv</code>.)
                    </p>
                  </div>
                </div>

                <div className="p-3.5 rounded-xl bg-[#1B1B29] border border-[#2B2B40]">
                  <p className="font-semibold text-white mb-1">Curated Parquet Manifests (data/curated/)</p>
                  <ul className="space-y-1 text-[#92929F] font-mono text-xs">
                    <li>• interactions_train_v1.2.0.parquet → 97,449 rows</li>
                    <li>• customer_features_v1.2.0.parquet → 8,000 rows (10 features)</li>
                  </ul>
                </div>
              </div>
            </Card>
          </div>
        </div>
      )}

      {/* ── TRACK 2: ONLINE SHOPPERS NOTEBOOK & REPORTS ─────────────────── */}
      {activeTab === 'track2' && (
        <div role="tabpanel" aria-labelledby="tab-track2" className="space-y-6 animate-fade-in">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-white">Notebook, Report & Presentation Experiments</h2>
              <p className="text-xs text-[#92929F] mt-0.5">
                Reported experiment results kept isolated by originating notebook or report version.
              </p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {[
                { id: 'notebook' as const, label: 'Online Shoppers Notebook (12,205)' },
                { id: 'classifiers' as const, label: 'Study 1: 7 Classifiers (20K)' },
                { id: 'report10m' as const, label: '10M Report & PPT Track' },
              ].map((b) => (
                <button
                  key={b.id}
                  type="button"
                  aria-pressed={subTrack2 === b.id}
                  onClick={() => setSubTrack2(b.id)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${subTrack2 === b.id
                      ? 'bg-[#7239EA]/12 border-[#7239EA]/35 text-[#7239EA]'
                      : 'bg-[#1B1B29] border-[#2B2B40] text-[#92929F] hover:text-white'
                    }`}
                >
                  {b.label}
                </button>
              ))}
            </div>
          </div>

          {subTrack2 === 'notebook' && (
            <div className="space-y-5">
              <Card className="p-4 border-[#7239EA]/20">
                <p className="text-xs text-[#92929F]">
                  <span className="font-semibold text-white">Source:</span>{' '}
                  <span className="font-mono text-[#7239EA]">{NOTEBOOK_TRACK.sourceFile}</span> — Public Online Shoppers Purchasing Intention dataset: 12,330 raw sessions → 125 duplicates removed →{' '}
                  <strong className="text-white">12,205 unique sessions</strong> (9,815 train / 2,390 test · 35 assembled features · class weights 0.5918 : 3.2244).
                </p>
              </Card>

              {/* Classification Metrics + Confusion Matrix */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <Card className="p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white">Logistic Regression Purchase Intent</h3>
                    <Badge variant="violet">3-Fold CV · ElasticNet</Badge>
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                    {[
                      { label: 'Accuracy', value: '87.28%' },
                      { label: 'ROC-AUC', value: '0.8920', help: 'ROC-AUC' },
                      { label: 'PR-AUC', value: '0.6184', help: 'PR-AUC' },
                      { label: 'Weighted F1', value: '87.72%' },
                      { label: 'Purchase Recall', value: '70.21%' },
                      { label: 'Purchase Precision', value: '58.91%' },
                    ].map((m) => (
                      <div key={m.label} className="p-3 rounded-xl bg-[#1B1B29] border border-[#2B2B40]">
                        <div className="flex items-center text-xs text-[#7E8299]">
                          <span>{m.label}</span>
                          {m.help && <MetricHelp metricKey={m.help} />}
                        </div>
                        <p className="text-base font-bold text-white tabular mt-1">{m.value}</p>
                      </div>
                    ))}
                  </div>
                  <p className="text-xs text-[#7E8299] leading-relaxed">
                    Note: Spark weighted multiclass metrics report 88.37% precision / 87.28% recall / 87.72% F1 across both classes; purchase-class metrics (minority class, 15.63% base rate) report 58.91% precision / 70.21% recall / 64.07% F1.
                  </p>
                </Card>

                <Card className="p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white">Test Confusion Matrix (2,390 sessions)</h3>
                    <Badge variant="cyan">80/20 Split · Seed 42</Badge>
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-center text-xs">
                    <div />
                    <div className="py-2 text-[#7E8299] font-semibold">Pred: No Purchase</div>
                    <div className="py-2 text-[#7E8299] font-semibold">Pred: Purchase</div>

                    <div className="flex items-center justify-end pr-2 text-[#7E8299] font-semibold">Actual: No</div>
                    <div className="p-4 rounded-xl bg-[#50CD89]/12 border border-[#50CD89]/30">
                      <p className="text-xs uppercase text-[#50CD89] font-semibold">True Negative</p>
                      <p className="text-xl font-bold text-white tabular mt-1">1,815</p>
                    </div>
                    <div className="p-4 rounded-xl bg-[#FFC700]/10 border border-[#FFC700]/25">
                      <p className="text-xs uppercase text-[#FFC700] font-semibold">False Positive</p>
                      <p className="text-xl font-bold text-white tabular mt-1">189</p>
                    </div>

                    <div className="flex items-center justify-end pr-2 text-[#7E8299] font-semibold">Actual: Yes</div>
                    <div className="p-4 rounded-xl bg-[#F1416C]/10 border border-[#F1416C]/25">
                      <p className="text-xs uppercase text-[#F1416C] font-semibold">False Negative</p>
                      <p className="text-xl font-bold text-white tabular mt-1">115</p>
                    </div>
                    <div className="p-4 rounded-xl bg-[#009EF7]/14 border border-[#009EF7]/35">
                      <p className="text-xs uppercase text-[#009EF7] font-semibold">True Positive</p>
                      <p className="text-xl font-bold text-white tabular mt-1">271</p>
                    </div>
                  </div>
                </Card>
              </div>

              {/* K-Means Silhouette Sweep & 3 Session Clusters */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <Card className="p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white">K-Means Silhouette Selection (K=2..6)</h3>
                    <div className="flex items-center gap-1">
                      <Badge variant="emerald">Peak K=3 (0.7280)</Badge>
                      <MetricHelp metricKey="Silhouette" />
                    </div>
                  </div>
                  <ResponsiveContainer width="100%" height={210}>
                    <LineChart data={NOTEBOOK_TRACK.kmeansSweep}>
                      <CartesianGrid strokeDasharray="2 4" stroke="rgba(255, 255, 255, 0.06)" />
                      <XAxis dataKey="k" {...axisStyle()} />
                      <YAxis domain={[0.2, 0.8]} {...axisStyle()} />
                      <Tooltip {...tt} />
                      <Line
                        type="monotone"
                        dataKey="silhouette"
                        name="Silhouette Score"
                        stroke="#009EF7"
                        strokeWidth={2.5}
                        dot={{ r: 5, fill: '#009EF7' }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </Card>

                <Card className="p-5 space-y-3">
                  <h3 className="text-sm font-semibold text-white">3 Session Clusters (12,205 sessions)</h3>
                  <DataTableRegion caption="K-Means session cluster profiles from Kaggle notebook" captionId="nb-clusters-cap">
                    <thead>
                      <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                        <th scope="col" className="py-2 pr-3 font-semibold">Cluster</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">Sessions</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">Avg Duration</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">Engagement</th>
                        <th scope="col" className="py-2 font-semibold">Purchase %</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#2B2B40]">
                      {NOTEBOOK_TRACK.kmeansClusters.map((c) => (
                        <tr key={c.cluster}>
                          <td className="py-2.5 pr-3 font-medium text-white">
                            C{c.cluster} · {c.label}
                          </td>
                          <td className="py-2.5 pr-3 tabular text-[#A1A5B7]">{formatNumber(c.sessions)}</td>
                          <td className="py-2.5 pr-3 tabular text-[#92929F]">{c.durationSec.toFixed(1)}s</td>
                          <td className="py-2.5 pr-3 tabular text-[#009EF7]">{c.engagement.toFixed(4)}</td>
                          <td className="py-2.5 tabular font-semibold text-[#50CD89]">{c.purchaseRatePct}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </DataTableRegion>
                </Card>
              </div>
            </div>
          )}

          {subTrack2 === 'classifiers' && (
            <Card className="p-5 space-y-5">
              <div>
                <Badge variant="violet" className="mb-2">Study 1 · Simulated Baseline</Badge>
                <h3 className="text-base font-bold text-white">{SIMULATED_CLASSIFIER_COMPARISON.sourceFile}</h3>
                <p className="text-xs text-[#92929F] mt-1">{SIMULATED_CLASSIFIER_COMPARISON.note}</p>
              </div>

              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={SIMULATED_CLASSIFIER_COMPARISON.models}>
                  <CartesianGrid strokeDasharray="2 4" stroke="rgba(255, 255, 255, 0.06)" />
                  <XAxis dataKey="model" {...axisStyle()} />
                  <YAxis domain={[0, 100]} {...axisStyle()} tickFormatter={(v) => `${v}%`} />
                  <Tooltip {...tt} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="accuracy" name="Accuracy (%)" fill="#009EF7" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="recall" name="Recall (%)" fill="#50CD89" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="f1" name="F1 Score (%)" fill="#7239EA" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>

              <DataTableRegion caption="Classifier benchmark comparison on 20,000 simulated sessions" captionId="cls-comp-cap">
                <thead>
                  <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                    <th scope="col" className="py-2 pr-4 font-semibold">Classifier</th>
                    <th scope="col" className="py-2 pr-4 font-semibold">Accuracy</th>
                    <th scope="col" className="py-2 pr-4 font-semibold">Recall</th>
                    <th scope="col" className="py-2 pr-4 font-semibold">F1-Score</th>
                    <th scope="col" className="py-2 font-semibold">ROC-AUC</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#2B2B40]">
                  {SIMULATED_CLASSIFIER_COMPARISON.models.map((m) => (
                    <tr key={m.model}>
                      <td className="py-2.5 pr-4 font-medium text-white">{m.model}</td>
                      <td className="py-2.5 pr-4 tabular text-[#A1A5B7]">{m.accuracy.toFixed(1)}%</td>
                      <td className="py-2.5 pr-4 tabular text-[#50CD89]">{m.recall.toFixed(1)}%</td>
                      <td className="py-2.5 pr-4 tabular text-[#7239EA]">{m.f1.toFixed(1)}%</td>
                      <td className="py-2.5 tabular font-mono text-[#009EF7]">{m.auc.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </DataTableRegion>
            </Card>
          )}

          {subTrack2 === 'report10m' && (
            <div className="space-y-5">
              <Card className="p-4 border-[#FFC700]/20">
                <p className="text-xs text-[#92929F]">
                  <span className="font-semibold text-white">Sources:</span>{' '}
                  <span className="font-mono text-[#FFC700]">{REPORT_10M_TRACK.sourceFile}</span> &{' '}
                  <span className="font-mono text-[#FFC700]">{REPORT_10M_TRACK.scaledPresentationTrack.sourceFile}</span>. Kept distinct from Track 1 snapshot and Track 3 CSV exports.
                </p>
              </Card>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <Card className="p-5 space-y-4">
                  <h3 className="text-sm font-semibold text-white">
                    Report Table 5.2 · ALS Ranking Comparison (Rank=50, Alpha=40.0)
                  </h3>
                  <DataTableRegion caption="ALS model comparison from project report Table 5.2" captionId="rep-als-cap">
                    <thead>
                      <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                        <th scope="col" className="py-2 pr-3 font-semibold">Configuration</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">RMSE</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">P@10</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">R@10</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">MAP@10</th>
                        <th scope="col" className="py-2 font-semibold">NDCG@10</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#2B2B40]">
                      {REPORT_10M_TRACK.alsComparison.map((row) => (
                        <tr key={row.model}>
                          <td className="py-2.5 pr-3 font-medium text-white">{row.model}</td>
                          <td className="py-2.5 pr-3 tabular font-mono text-[#FFC700]">{row.rmse.toFixed(3)}</td>
                          <td className="py-2.5 pr-3 tabular font-mono text-[#009EF7]">{row.precisionAt10.toFixed(3)}</td>
                          <td className="py-2.5 pr-3 tabular font-mono text-[#50CD89]">{row.recallAt10.toFixed(3)}</td>
                          <td className="py-2.5 pr-3 tabular font-mono text-[#7239EA]">{row.mapAt10.toFixed(3)}</td>
                          <td className="py-2.5 tabular font-mono text-white font-semibold">{row.ndcgAt10.toFixed(3)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </DataTableRegion>
                </Card>

                <Card className="p-5 space-y-3">
                  <h3 className="text-sm font-semibold text-white">Report Fig. 5.3 · ALS Metrics Across Cutoff K</h3>
                  <ResponsiveContainer width="100%" height={220}>
                    <LineChart data={REPORT_10M_TRACK.alsCutoffCurve}>
                      <CartesianGrid strokeDasharray="2 4" stroke="rgba(255, 255, 255, 0.06)" />
                      <XAxis dataKey="k" {...axisStyle()} />
                      <YAxis domain={[0.1, 0.45]} {...axisStyle()} />
                      <Tooltip {...tt} />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Line type="monotone" dataKey="recall" name="Recall@K" stroke="#50CD89" strokeWidth={2} />
                      <Line type="monotone" dataKey="ndcg" name="NDCG@K" stroke="#009EF7" strokeWidth={2} />
                      <Line type="monotone" dataKey="precision" name="Precision@K" stroke="#7239EA" strokeWidth={2} />
                      <Line type="monotone" dataKey="map" name="MAP@K" stroke="#FFC700" strokeWidth={2} strokeDasharray="4 4" />
                    </LineChart>
                  </ResponsiveContainer>
                </Card>
              </div>

              <Card className="p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold text-white">
                      Report Table 5.3 · 6-Cluster Customer Profiles (100,000 Customer Sample)
                    </h3>
                    <p className="text-xs text-[#7E8299]">
                      Reported Silhouette = {REPORT_10M_TRACK.kmeansReportSummary.silhouette} · WSSSE ={' '}
                      {formatNumber(REPORT_10M_TRACK.kmeansReportSummary.wssse)}
                    </p>
                  </div>
                  <Badge variant="violet">K = 6 · Report Track</Badge>
                </div>
                <DataTableRegion caption="K=6 Customer Segmentation from Project Report Table 5.3" captionId="rep-km-cap">
                  <thead>
                    <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                      <th scope="col" className="py-2 pr-3 font-semibold">Segment</th>
                      <th scope="col" className="py-2 pr-3 font-semibold">Customers</th>
                      <th scope="col" className="py-2 pr-3 font-semibold">Avg Spend ($)</th>
                      <th scope="col" className="py-2 pr-3 font-semibold">Freq</th>
                      <th scope="col" className="py-2 pr-3 font-semibold">Recency</th>
                      <th scope="col" className="py-2 font-semibold">Behavioral Profile</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#2B2B40]">
                    {REPORT_10M_TRACK.kmeansReportSummary.clusters.map((c) => (
                      <tr key={c.cluster}>
                        <td className="py-2.5 pr-3 font-medium text-white">
                          C{c.cluster} · {c.label}
                        </td>
                        <td className="py-2.5 pr-3 tabular text-[#A1A5B7]">
                          {formatNumber(c.count)} ({c.sharePct}%)
                        </td>
                        <td className="py-2.5 pr-3 tabular text-[#50CD89]">${c.avgSpendUsd.toFixed(2)}</td>
                        <td className="py-2.5 pr-3 tabular text-[#A1A5B7]">{c.freq}</td>
                        <td className="py-2.5 pr-3 tabular text-[#92929F]">{c.recencyDays}d</td>
                        <td className="py-2.5 text-[#92929F]">{c.profile}</td>
                      </tr>
                    ))}
                  </tbody>
                </DataTableRegion>
              </Card>
            </div>
          )}
        </div>
      )}

      {/* ── TRACK 3: SEPARATE CSV ANALYSIS EXPORTS ──────────────────────── */}
      {activeTab === 'track3' && (
        <div role="tabpanel" aria-labelledby="tab-track3" className="space-y-6 animate-fade-in">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-white">Separate CSV Analysis Exports (<span className="font-mono text-[#50CD89]">csv files/</span>)</h2>
              <p className="text-xs text-[#92929F] mt-0.5">
                Server-read summary evaluations & streamed pagination over multi-million-row CSV exports.{' '}
                <strong className="text-[#FFC700]">Note: No currency unit is specified in these CSV files.</strong>
              </p>
            </div>
            <Badge variant="emerald">10,000,000 Transactions Export</Badge>
          </div>

          {sumLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {[0, 1, 2].map((i) => (
                <Card key={i} className="p-5 h-36">
                  <Skeleton className="h-4 w-32 mb-3" />
                  <Skeleton className="h-7 w-24 mb-2" />
                  <Skeleton className="h-3 w-full" />
                </Card>
              ))}
            </div>
          ) : !csvSummaries?.available ? (
            <EmptyState
              icon={<FileSpreadsheet size={32} />}
              title="CSV Export Directory Unavailable"
              description={csvSummaries?.error || 'Could not locate csv files directory on the Next.js server.'}
            />
          ) : (
            <>
              {/* Evaluation Cards directly from small CSV files */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {hvEvalRow && (
                  <Card className="p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <Badge variant="cyan">high_value_customer_evaluation.csv</Badge>
                      <MetricHelp metricKey="ROC-AUC" />
                    </div>
                    <h3 className="text-sm font-bold text-white">High-Value Customer Classifier</h3>
                    <p className="text-xs text-[#92929F]">
                      {hvEvalRow.Model} · Threshold: <span className="font-mono text-white">{hvEvalRow.Spending_Threshold}</span> (unit unspecified)
                    </p>
                    <div className="grid grid-cols-3 gap-2 text-center pt-1">
                      {[
                        { l: 'Accuracy', v: `${(Number(hvEvalRow.Accuracy) * 100).toFixed(2)}%` },
                        { l: 'Precision', v: `${(Number(hvEvalRow.Precision) * 100).toFixed(2)}%` },
                        { l: 'Recall', v: `${(Number(hvEvalRow.Recall) * 100).toFixed(2)}%` },
                        { l: 'F1', v: `${(Number(hvEvalRow.F1_Score) * 100).toFixed(2)}%` },
                        { l: 'ROC-AUC', v: Number(hvEvalRow.ROC_AUC).toFixed(4) },
                        { l: 'PR-AUC', v: Number(hvEvalRow.PR_AUC).toFixed(4) },
                      ].map((m) => (
                        <div key={m.l} className="p-2 rounded-lg bg-[#1B1B29] border border-[#2B2B40]">
                          <p className="text-xs text-[#7E8299]">{m.l}</p>
                          <p className="text-xs font-mono font-bold text-[#50CD89] mt-0.5">{m.v}</p>
                        </div>
                      ))}
                    </div>
                  </Card>
                )}

                {kmEvalRow && (
                  <Card className="p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <Badge variant="violet">kmeans_evaluation.csv</Badge>
                      <MetricHelp metricKey="Silhouette" />
                    </div>
                    <h3 className="text-sm font-bold text-white">K-Means Segmentation Export</h3>
                    <p className="text-xs text-[#92929F]">
                      K = {kmEvalRow.Number_of_Clusters} clusters across customer analytics features
                    </p>
                    <div className="grid grid-cols-2 gap-2 pt-1">
                      <div className="p-3 rounded-lg bg-[#1B1B29] border border-[#2B2B40]">
                        <p className="text-xs text-[#7E8299]">Silhouette Score</p>
                        <p className="text-base font-mono font-bold text-[#7239EA] mt-0.5">
                          {Number(kmEvalRow.Silhouette_Score).toFixed(4)}
                        </p>
                      </div>
                      <div className="p-3 rounded-lg bg-[#1B1B29] border border-[#2B2B40]">
                        <p className="text-xs text-[#7E8299]">Training Cost</p>
                        <p className="text-base font-mono font-bold text-white mt-0.5">
                          {formatNumber(Math.round(Number(kmEvalRow.Training_Cost)))}
                        </p>
                      </div>
                    </div>
                    <p className="text-xs text-[#FFC700] leading-snug">
                      Discrepancy notice: customer_segment_report.csv aggregates 999,949 customers, whereas customer_cluster_assignments.csv contains 375,606 rows.
                    </p>
                  </Card>
                )}

                {alsEvalRow && (
                  <Card className="p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <Badge variant="blue">als_evaluation_improved.csv</Badge>
                      <MetricHelp metricKey="NDCG@K" />
                    </div>
                    <h3 className="text-sm font-bold text-white">Implicit ALS Export Evaluation</h3>
                    <p className="text-xs text-[#92929F]">
                      {alsEvalRow.Algorithm} · Factors={alsEvalRow.Factors} · Iter={alsEvalRow.Iterations} ·{' '}
                      {formatNumber(Number(alsEvalRow.Evaluated_Customers))} customers
                    </p>
                    <div className="grid grid-cols-2 gap-2 pt-1">
                      {[
                        { l: 'Precision@10', v: Number(alsEvalRow['Precision@10']).toFixed(6) },
                        { l: 'Recall@10', v: Number(alsEvalRow['Recall@10']).toFixed(6) },
                        { l: 'Hit_Rate@10', v: Number(alsEvalRow['Hit_Rate@10']).toFixed(4) },
                        { l: 'NDCG@10', v: Number(alsEvalRow['NDCG@10']).toFixed(6) },
                      ].map((m) => (
                        <div key={m.l} className="p-2 rounded-lg bg-[#1B1B29] border border-[#2B2B40]">
                          <p className="text-xs text-[#7E8299]">{m.l}</p>
                          <p className="text-xs font-mono font-bold text-[#009EF7] mt-0.5">{m.v}</p>
                        </div>
                      ))}
                    </div>
                  </Card>
                )}
              </div>

              {/* Category & Regional Aggregations */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <Card className="p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white">Category Summary (10M Transactions)</h3>
                    <Badge variant="gray">Unit Unspecified</Badge>
                  </div>
                  <ResponsiveContainer width="100%" height={200}>
                    <BarChart data={catChartData}>
                      <CartesianGrid strokeDasharray="2 4" stroke="rgba(255, 255, 255, 0.06)" />
                      <XAxis dataKey="category" {...axisStyle()} />
                      <YAxis {...axisStyle()} tickFormatter={(v) => formatNumber(v, true)} />
                      <Tooltip {...tt} formatter={(v: number) => [formatNumber(v), 'Recorded Revenue (unspecified unit)']} />
                      <Bar dataKey="revenue" radius={[5, 5, 0, 0]} maxBarSize={44}>
                        {catChartData.map((_, i) => (
                          <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </Card>

                <Card className="p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white">Regional Summary (4 Regions · 10M Txns)</h3>
                    <Badge variant="gray">Unit Unspecified</Badge>
                  </div>
                  <ResponsiveContainer width="100%" height={200}>
                    <BarChart data={regChartData}>
                      <CartesianGrid strokeDasharray="2 4" stroke="rgba(255, 255, 255, 0.06)" />
                      <XAxis dataKey="region" {...axisStyle()} />
                      <YAxis {...axisStyle()} tickFormatter={(v) => formatNumber(v, true)} />
                      <Tooltip {...tt} formatter={(v: number) => [formatNumber(v), 'Recorded Revenue (unspecified unit)']} />
                      <Bar dataKey="revenue" fill="#50CD89" radius={[5, 5, 0, 0]} maxBarSize={48} />
                    </BarChart>
                  </ResponsiveContainer>
                </Card>
              </div>

              {/* Customer Segment Report CSV (4 clusters) */}
              {segReportRows.length > 0 && (
                <Card className="p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white">
                      customer_segment_report.csv (4 Clusters · 999,949 Customers)
                    </h3>
                    <Badge variant="gray">Spending unit unspecified</Badge>
                  </div>
                  <DataTableRegion caption="4-Cluster report from customer_segment_report.csv" captionId="csv-seg-cap">
                    <thead>
                      <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                        <th scope="col" className="py-2 pr-3 font-semibold">Cluster</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">Customers</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">Avg Txns</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">Avg Spending</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">Avg Order Value</th>
                        <th scope="col" className="py-2 pr-3 font-semibold">Avg Categories</th>
                        <th scope="col" className="py-2 font-semibold">Avg Recency (d)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#2B2B40]">
                      {segReportRows.map((r) => (
                        <tr key={r.cluster}>
                          <td className="py-2.5 pr-3 font-mono font-semibold text-[#009EF7]">Cluster {r.cluster}</td>
                          <td className="py-2.5 pr-3 tabular text-white">{formatNumber(Number(r.customer_count))}</td>
                          <td className="py-2.5 pr-3 tabular text-[#A1A5B7]">{r.avg_transactions}</td>
                          <td className="py-2.5 pr-3 tabular text-[#50CD89]">{formatNumber(Number(r.avg_spending))}</td>
                          <td className="py-2.5 pr-3 tabular text-[#A1A5B7]">{r.avg_order_value}</td>
                          <td className="py-2.5 pr-3 tabular text-[#A1A5B7]">{r.avg_categories}</td>
                          <td className="py-2.5 tabular text-[#92929F]">{r.avg_recency}</td>
                        </tr>
                      ))}
                    </tbody>
                  </DataTableRegion>
                </Card>
              )}

              {/* Server-Paginated Large CSV Slice Explorer */}
              <Card elevated className="p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="text-sm font-bold text-white">Paginated Large-Export Explorer</h3>
                    <p className="text-xs text-[#92929F] mt-0.5">
                      Streams bounded 15-row pages server-side via <code className="font-mono text-[#009EF7]">/api/research</code> without loading large CSVs into the browser.
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <label htmlFor="csv-file-select" className="visually-hidden">Select CSV export file</label>
                    <select
                      id="csv-file-select"
                      value={selectedCsv}
                      onChange={(e) => {
                        setSelectedCsv(e.target.value)
                        setCsvPage(1)
                      }}
                      className="px-3 py-1.5 rounded-lg text-xs text-white bg-[#1B1B29] border border-white/16 focus:outline-none"
                    >
                      {LARGE_CSV_OPTIONS.map((opt) => (
                        <option key={opt.file} value={opt.file}>
                          {opt.label}
                        </option>
                      ))}
                    </select>

                    <form
                      onSubmit={(e) => {
                        e.preventDefault()
                        setCsvSearch(csvSearchInput)
                        setCsvPage(1)
                      }}
                      className="flex items-center gap-1.5"
                    >
                      <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[#1B1B29] border border-white/16">
                        <Search size={12} className="text-[#7E8299]" aria-hidden="true" />
                        <input
                          type="search"
                          aria-label="Filter sampled CSV rows"
                          value={csvSearchInput}
                          onChange={(e) => setCsvSearchInput(e.target.value)}
                          placeholder="Filter (first 50K rows)…"
                          className="bg-transparent text-xs text-white placeholder-[#7E8299] focus:outline-none w-36"
                        />
                      </div>
                      <Button type="submit" size="sm" variant="outline">
                        Filter
                      </Button>
                    </form>
                  </div>
                </div>

                {sliceLoading ? (
                  <div className="space-y-2">
                    {Array.from({ length: 6 }).map((_, i) => (
                      <Skeleton key={i} className="h-9 w-full" />
                    ))}
                  </div>
                ) : csvSlice?.rows?.length > 0 ? (
                  <>
                    <DataTableRegion caption={`Paginated rows from ${selectedCsv}`} captionId="csv-slice-cap">
                      <thead>
                        <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                          {csvSlice.headers.map((h: string) => (
                            <th key={h} scope="col" className="py-2 pr-4 font-semibold whitespace-nowrap">
                              {h}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#2B2B40]">
                        {csvSlice.rows.map((row: Record<string, string>, idx: number) => (
                          <tr key={idx} className="hover:bg-white/[0.03]">
                            {csvSlice.headers.map((h: string) => (
                              <td key={h} className="py-2 pr-4 font-mono text-xs text-[#A1A5B7] whitespace-nowrap">
                                {row[h]}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </DataTableRegion>

                    <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                      <p className="text-xs text-[#7E8299]">
                        {csvSlice.meta?.description} · Page {csvPage} ({csvSlice.meta?.sizeLabel})
                      </p>
                      <div className="flex items-center gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={csvPage <= 1}
                          onClick={() => setCsvPage((p) => Math.max(1, p - 1))}
                        >
                          <ChevronLeft size={13} aria-hidden="true" />
                          Previous
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={csvSlice.rows.length < 15}
                          onClick={() => setCsvPage((p) => p + 1)}
                        >
                          Next
                          <ChevronRight size={13} aria-hidden="true" />
                        </Button>
                      </div>
                    </div>
                  </>
                ) : (
                  <EmptyState
                    title="No matching rows found"
                    description={
                      csvSearch
                        ? 'Try clearing your search filter or searching an ID from page 1.'
                        : 'No rows returned for this slice.'
                    }
                    action={
                      csvSearch ? (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            setCsvSearchInput('')
                            setCsvSearch('')
                            setCsvPage(1)
                          }}
                        >
                          Clear Filter
                        </Button>
                      ) : undefined
                    }
                  />
                )}
              </Card>
            </>
          )}
        </div>
      )}
    </div>
  )
}
