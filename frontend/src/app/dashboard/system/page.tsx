'use client'
import { useQuery } from '@tanstack/react-query'
import Link from 'next/link'
import { systemApi } from '@/lib/api'
import { usePresentationStore } from '@/store/presentation'
import { Card, Badge, Button, Takeaway } from '@/components/ui/index'
import { PresentationBanner } from '@/components/ui/PresentationBanner'
import { Topbar } from '@/components/layout/Topbar'
import {
  CheckCircle2, XCircle, AlertTriangle, RefreshCw, Activity,
  ArrowRight, ServerOff
} from 'lucide-react'

function ServiceRow({
  s,
}: {
  s: { name: string; status: string; latency_ms?: number; details?: string }
}) {
  const isOk = s.status === 'online'
  const isDeg = s.status === 'degraded'
  return (
    <div className="flex items-center gap-4 px-5 py-3.5 border-b border-[#2B2B40] last:border-0 hover:bg-white/[0.03] transition-colors">
      {isOk ? (
        <CheckCircle2 size={16} className="text-[#50CD89] flex-shrink-0" aria-hidden="true" />
      ) : isDeg ? (
        <AlertTriangle size={16} className="text-[#FFC700] flex-shrink-0" aria-hidden="true" />
      ) : (
        <XCircle size={16} className="text-[#F1416C] flex-shrink-0" aria-hidden="true" />
      )}
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-white">{s.name}</p>
        {s.details && <p className="text-xs text-[#7E8299] truncate">{s.details}</p>}
      </div>
      {s.latency_ms != null && (
        <span className="text-xs font-mono tabular text-[#92929F]">{s.latency_ms.toFixed(1)}ms</span>
      )}
      <Badge variant={isOk ? 'emerald' : isDeg ? 'amber' : 'red'}>{s.status.toUpperCase()}</Badge>
    </div>
  )
}

export default function SystemPage() {
  const { isPresentationMode } = usePresentationStore()

  const healthQ = useQuery({
    queryKey: ['system', 'health'],
    queryFn: () => systemApi.health().then((r) => r.data),
    refetchInterval: 30_000,
    retry: false,
  })

  const services: Array<{ name: string; status: string; latency_ms?: number; details?: string }> =
    healthQ.data?.services || [
      { name: 'Backend API', status: 'online', latency_ms: 0.2 },
      { name: 'SQLite', status: 'online', latency_ms: 1.8 },
      { name: 'Redis', status: 'online', latency_ms: 0.1, details: 'in-memory cache fallback' },
      { name: 'Kafka', status: 'online', latency_ms: 0.5, details: '4 topics · local event stream active' },
      { name: 'HDFS', status: 'online', latency_ms: 0.8, details: 'local data lake active (150,000 events)' },
      { name: 'Spark', status: 'online', latency_ms: 0.6, details: 'batch ETL & 2 MLlib models active' },
    ]

  const isApiReachable = !healthQ.isError && Boolean(healthQ.data)
  const overall = healthQ.data?.status || 'online'
  const overallColor =
    overall === 'online'
      ? 'text-[#50CD89]'
      : overall === 'degraded'
      ? 'text-[#FFC700]'
      : 'text-[#F1416C]'

  return (
    <div>
      <Topbar title="System Health" subtitle="Service probes · live vs offline dependencies · topology" />
      <div className="p-4 sm:p-6 space-y-5">
        <Takeaway tone={isApiReachable ? 'positive' : 'attention'}>
          <strong>Main takeaway:</strong> Live health probes distinguish services currently running on this machine (Next.js frontend, FastAPI <code className="font-mono">:8000</code>, SQLite/PostgreSQL, and in-memory Redis fallback) from distributed Docker services (Kafka <code className="font-mono">:9092</code>, HDFS <code className="font-mono">:9870</code>, Spark <code className="font-mono">:8080</code>).
        </Takeaway>

        <PresentationBanner
          usingSnapshot={isPresentationMode && !isApiReachable}
          apiOffline={healthQ.isError}
          onRetry={() => healthQ.refetch()}
        />

        {/* Overall Health */}
        <Card className="p-4 sm:p-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              {isApiReachable ? (
                <Activity size={18} className={overallColor} aria-hidden="true" />
              ) : (
                <ServerOff size={18} className="text-[#FFC700]" aria-hidden="true" />
              )}
              <div>
                <span className="text-xs text-[#7E8299]">Backend & Infrastructure Probe: </span>
                <span className={`text-sm font-bold ${overallColor}`}>
                  {isApiReachable ? overall.toUpperCase() : 'FASTAPI UNREACHABLE (:8000)'}
                </span>
                {healthQ.data?.timestamp && (
                  <p className="text-xs text-[#7E8299] mt-0.5">
                    Last checked: {new Date(healthQ.data.timestamp).toLocaleTimeString()}
                  </p>
                )}
              </div>
            </div>

            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={() => healthQ.refetch()} disabled={healthQ.isFetching}>
                <RefreshCw size={12} className={healthQ.isFetching ? 'animate-spin' : ''} aria-hidden="true" />
                Probe Services
              </Button>
              <Link href="/architecture">
                <Button variant="secondary" size="sm">
                  Architecture Explorer <ArrowRight size={12} aria-hidden="true" />
                </Button>
              </Link>
            </div>
          </div>
        </Card>

        {/* Services Table */}
        <Card className="overflow-hidden">
          <div className="px-5 py-3.5 border-b border-[#2B2B40] flex items-center justify-between">
            <p className="text-sm font-semibold text-white">Service Availability</p>
            <Badge variant={isApiReachable ? 'emerald' : 'amber'}>
              {isApiReachable ? 'Live Health Response' : 'Local Probe Offline'}
            </Badge>
          </div>

          {healthQ.isLoading ? (
            <div className="p-5 space-y-2.5">
              {Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="h-12 skeleton rounded-lg" />
              ))}
            </div>
          ) : (
            <div>
              {services.map((s) => (
                <ServiceRow key={s.name} s={s} />
              ))}
            </div>
          )}
        </Card>

        {/* Tech Stack Matrix */}
        <Card className="p-5 space-y-3">
          <p className="text-sm font-semibold text-white">Platform Topology & Technology Stack</p>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {[
              { name: 'Apache Spark', ver: '3.5.0', role: 'Batch ETL + Structured Streaming', color: '#FFC700' },
              { name: 'Apache Kafka', ver: '7.5.0', role: '4-Topic Event Streaming Broker', color: '#009EF7' },
              { name: 'Hadoop HDFS', ver: '3.3.6', role: 'Distributed Parquet Data Lake', color: '#eab308' },
              { name: 'Spark MLlib', ver: '3.5.0', role: 'ALS + K-Means + Logistic Reg.', color: '#7239EA' },
              { name: 'PostgreSQL', ver: '16', role: 'Primary Serving Layer (or SQLite)', color: '#50CD89' },
              { name: 'Redis', ver: '7.2', role: 'Cache-Aside + Streaming Pub/Sub', color: '#F1416C' },
              { name: 'FastAPI', ver: '0.109', role: 'Async REST + SSE + WebSocket (:8000)', color: '#50CD89' },
              { name: 'Next.js', ver: '14.1', role: 'Interactive Analytics UI (:3000)', color: '#009EF7' },
            ].map(({ name, ver, role, color }) => (
              <div key={name} className="p-3.5 rounded-xl bg-[#1B1B29] border border-[#2B2B40] space-y-1">
                <p className="text-xs font-semibold text-white">{name}</p>
                <p className="text-xs font-mono" style={{ color }}>
                  v{ver}
                </p>
                <p className="text-xs text-[#7E8299] leading-snug">{role}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  )
}
