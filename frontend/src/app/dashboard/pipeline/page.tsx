'use client'
import { useState } from 'react'
import { systemApi } from '@/lib/api'
import { SNAPSHOT } from '@/data/snapshotClient'
import { useLiveOrSnapshot } from '@/lib/useLiveOrSnapshot'
import { formatNumber, formatDuration, relativeTime } from '@/lib/utils'
import { Card, Badge, EmptyState, DataTableRegion, ApiOfflinePanel, Takeaway } from '@/components/ui/index'
import { PresentationBanner } from '@/components/ui/PresentationBanner'
import { Topbar } from '@/components/layout/Topbar'
import toast from 'react-hot-toast'
import { CheckCircle2, XCircle, Clock, Loader, ChevronRight, Copy, Check } from 'lucide-react'

const JOB_META: Record<string, { label: string; desc: string; stage: string }> = {
  ingestion_job:           { label: 'Data Ingestion',      desc: 'CSV → HDFS partitioned Parquet (year/month/event_type)',    stage: '1' },
  cleaning_job:            { label: 'Data Cleaning',       desc: 'Dedup · nulls · FK validation · quality report → DB',       stage: '2' },
  feature_engineering_job: { label: 'Feature Engineering', desc: 'Interaction matrix · StandardScaler · customer features',   stage: '3' },
  sales_analytics_job:     { label: 'Spark SQL Analytics', desc: '14 analytics tables · window functions · MoM growth',       stage: '4' },
  recommendation_job:      { label: 'ALS Training',        desc: 'Matrix factorization · top-K generation → DB',              stage: '5' },
  evaluation_job:          { label: 'Model Evaluation',    desc: 'Precision@K · Recall@K · MAP@K · NDCG@K',                   stage: '6' },
  segmentation_job:        { label: 'K-Means Segmentation',desc: 'Elbow method · silhouette · segment labels → DB',           stage: '7' },
  streaming_job:           { label: 'Kafka Streaming',     desc: 'Structured Streaming · sliding windows → Redis pub/sub',    stage: '8' },
}

const PIPELINE_COMMANDS = [
  { cmd: 'make pipeline-full',        label: 'Full Pipeline',   color: '#009EF7' },
  { cmd: 'make generate-data-medium', label: 'Generate 1M',     color: '#50CD89' },
  { cmd: 'make train-recommender',    label: 'Train ALS',       color: '#7239EA' },
  { cmd: 'make train-segmentation',   label: 'Train K-Means',   color: '#a855f7' },
  { cmd: 'make analytics',            label: 'Run Analytics',   color: '#FFC700' },
  { cmd: 'make clean-data',           label: 'Clean Data',      color: '#50CD89' },
  { cmd: 'make streaming-start',      label: 'Start Streaming', color: '#ec4899' },
  { cmd: 'make hdfs-init',            label: 'Init HDFS',       color: '#eab308' },
]

function StatusIcon({ s }: { s: string }) {
  if (s === 'completed') return <CheckCircle2 size={15} className="text-[#50CD89]" aria-hidden="true" />
  if (s === 'failed') return <XCircle size={15} className="text-[#F1416C]" aria-hidden="true" />
  if (s === 'running') return <Loader size={15} className="text-[#009EF7] animate-spin" aria-hidden="true" />
  return <Clock size={15} className="text-[#7E8299]" aria-hidden="true" />
}

const STATUS_BADGE: Record<string, string> = {
  completed: 'bg-[#50CD89]/12 text-[#50CD89] border-[#50CD89]/25',
  running:   'bg-[#009EF7]/14 text-[#009EF7] border-[#009EF7]/30',
  failed:    'bg-[#F1416C]/12 text-[#F1416C] border-[#F1416C]/25',
  not_run:   'bg-[#1B1B29] text-[#92929F] border-[#2B2B40]',
}

export default function PipelinePage() {
  const [copiedCmd, setCopiedCmd] = useState<string | null>(null)

  const pipeQ = useLiveOrSnapshot({
    queryKey: ['system', 'pipeline'],
    queryFn: () => systemApi.pipelineStatus().then((r) => r.data),
    snapshotData: SNAPSHOT.pipeline,
    refetchInterval: 15_000,
  })

  const pipeline = pipeQ.data?.pipeline || []
  const ORDER = Object.keys(JOB_META)

  const handleCopy = async (cmd: string) => {
    try {
      await navigator.clipboard.writeText(cmd)
      setCopiedCmd(cmd)
      toast.success(`Copied: ${cmd}`)
      setTimeout(() => setCopiedCmd(null), 1800)
    } catch {
      toast.error('Clipboard access unavailable')
    }
  }

  return (
    <div id="tour-pipeline-anchor">
      <Topbar title="Spark & HDFS Pipeline" subtitle="8-stage Spark batch & streaming orchestration · job execution history" />
      <div className="p-4 sm:p-6 space-y-5">
        <Takeaway tone="positive">
          <strong>Main takeaway:</strong> All <strong>7 batch pipeline stages</strong> (ingestion → cleaning → feature engineering → Spark SQL analytics → ALS training → evaluation → K-Means segmentation) completed in <strong>125.1 seconds</strong> across <strong>150,000</strong> events, writing curated tables to PostgreSQL/SQLite and hot keys to Redis.
        </Takeaway>

        <PresentationBanner
          usingSnapshot={pipeQ.usingSnapshot}
          apiOffline={pipeQ.apiOffline}
          onRetry={() => pipeQ.refetch()}
        />

        {pipeQ.isError && (
          <ApiOfflinePanel
            onRetry={() => pipeQ.refetch()}
            requiredServices={['FastAPI (:8000)', 'PostgreSQL / SQLite']}
          />
        )}

        {/* Flow diagram */}
        <Card className="p-5">
          <p className="text-sm font-semibold text-white mb-4">Ordered Pipeline Flow</p>
          <div className="flex flex-wrap items-center gap-2">
            {ORDER.map((job, i) => {
              const run = pipeline.find((p: { job_name: string }) => p.job_name === job)
              const status = run?.status || 'not_run'
              return (
                <div key={job} className="flex items-center gap-2">
                  <div
                    className={`px-3 py-1.5 rounded-xl text-xs font-medium border ${
                      status === 'completed'
                        ? 'border-[#50CD89]/30 bg-[#50CD89]/10 text-[#50CD89]'
                        : status === 'running'
                        ? 'border-[#009EF7]/35 bg-[#009EF7]/12 text-[#009EF7]'
                        : status === 'failed'
                        ? 'border-[#F1416C]/25 bg-red-500/12 text-[#F1416C]'
                        : 'border-[#2B2B40] bg-[#1B1B29] text-[#7E8299]'
                    }`}
                  >
                    {JOB_META[job].stage}. {JOB_META[job].label}
                  </div>
                  {i < ORDER.length - 1 && <ChevronRight size={13} className="text-[#7E8299]" aria-hidden="true" />}
                </div>
              )
            })}
          </div>
        </Card>

        {/* Job Execution History */}
        <Card className="overflow-hidden">
          <div className="px-5 py-3.5 border-b border-[#2B2B40] flex items-center justify-between">
            <p className="text-sm font-semibold text-white">Job Execution History</p>
            <Badge variant={pipeQ.usingSnapshot ? 'cyan' : 'emerald'}>
              {pipeQ.usingSnapshot ? 'Recorded History' : 'Live Registry'}
            </Badge>
          </div>
          {pipeQ.isLoading ? (
            <div className="p-5 space-y-2.5">
              {Array.from({ length: 8 }).map((_, i) => (
                <div key={i} className="h-12 skeleton rounded-lg" />
              ))}
            </div>
          ) : pipeline.length === 0 ? (
            <EmptyState title="No pipeline runs recorded" description="Run make pipeline-full locally to populate job runs." />
          ) : (
            <DataTableRegion caption="Pipeline job stages, record counts, durations and timestamps" captionId="pipe-table-cap">
              <thead>
                <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                  <th scope="col" className="py-2.5 px-4 font-semibold">Stage</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Job</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Records</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Duration</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Status</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Last Run</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#2B2B40]">
                {ORDER.map((job) => {
                  const run = pipeline.find((p: { job_name: string }) => p.job_name === job)
                  const status = run?.status || 'not_run'
                  const meta = JOB_META[job]
                  return (
                    <tr key={job} className="hover:bg-white/[0.03] transition-colors">
                      <td className="py-3 px-4 font-mono text-[#7E8299]">{meta.stage}</td>
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2.5">
                          <StatusIcon s={status} />
                          <div>
                            <p className="text-xs font-semibold text-white">{meta.label}</p>
                            <p className="text-xs text-[#7E8299]">{meta.desc}</p>
                          </div>
                        </div>
                      </td>
                      <td className="py-3 px-4 font-mono tabular text-[#A1A5B7]">
                        {run?.total_records != null ? formatNumber(Number(run.total_records || 0)) : '—'}
                      </td>
                      <td className="py-3 px-4 font-mono tabular text-[#92929F]">
                        {run?.duration_seconds != null ? formatDuration(Number(run.duration_seconds)) : '—'}
                      </td>
                      <td className="py-3 px-4">
                        <span
                          className={`inline-block px-2 py-0.5 rounded-full border text-xs font-medium ${
                            STATUS_BADGE[status] || STATUS_BADGE.not_run
                          }`}
                        >
                          {status === 'not_run' ? 'Not run' : status.charAt(0).toUpperCase() + status.slice(1)}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-xs text-[#7E8299] whitespace-nowrap">
                        {run?.run_at ? relativeTime(run.run_at) : '—'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </DataTableRegion>
          )}
        </Card>

        {/* Copyable CLI Commands */}
        <Card className="p-5 space-y-3">
          <div>
            <p className="text-sm font-semibold text-white">Pipeline CLI Commands (Copy to Run Locally)</p>
            <p className="text-xs text-[#7E8299] mt-0.5">
              These Makefile targets execute from the project root directory. Selecting a card copies the command to your clipboard.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
            {PIPELINE_COMMANDS.map(({ cmd, label, color }) => {
              const isCopied = copiedCmd === cmd
              return (
                <button
                  key={cmd}
                  type="button"
                  onClick={() => handleCopy(cmd)}
                  aria-label={`Copy command ${cmd}`}
                  className="text-left p-3.5 rounded-xl bg-[#1B1B29] hover:bg-[#26273B] border border-[#2B2B40] hover:border-[#009EF7]/45 transition-colors flex items-start justify-between gap-2"
                >
                  <div>
                    <p className="text-xs font-semibold mb-1" style={{ color }}>
                      {label}
                    </p>
                    <p className="text-xs font-mono text-[#A1A5B7]">{cmd}</p>
                  </div>
                  {isCopied ? (
                    <Check size={14} className="text-[#50CD89] flex-shrink-0 mt-0.5" aria-hidden="true" />
                  ) : (
                    <Copy size={14} className="text-[#7E8299] flex-shrink-0 mt-0.5" aria-hidden="true" />
                  )}
                </button>
              )
            })}
          </div>
        </Card>
      </div>
    </div>
  )
}
