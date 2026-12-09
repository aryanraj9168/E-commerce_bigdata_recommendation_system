'use client'
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ARCHITECTURE_NODES, BIG_DATA_5VS, DOCUMENTED_INTERACTION_WEIGHTS } from '@/data/researchTracks'
import { systemApi } from '@/lib/api'
import { Card, Badge, StatusDot, DataTableRegion } from '@/components/ui/index'
import {
  ArrowRight, Layers, Cpu, Database, Server, Radio, HardDrive,
  Sparkles, Monitor, CheckCircle2, AlertCircle
} from 'lucide-react'

const ACCENT_STYLES: Record<string, { border: string; bg: string; text: string; badge: 'cyan' | 'blue' | 'violet' | 'emerald' | 'amber' | 'orange' }> = {
  cyan:    { border: 'border-[#009EF7]/40', bg: 'bg-[#009EF7]/8',   text: 'text-[#009EF7]', badge: 'cyan' },
  blue:    { border: 'border-[#009EF7]/40', bg: 'bg-[#009EF7]/8',   text: 'text-[#009EF7]', badge: 'blue' },
  violet:  { border: 'border-[#7239EA]/40', bg: 'bg-[#7239EA]/8',   text: 'text-[#7239EA]', badge: 'violet' },
  emerald: { border: 'border-[#50CD89]/40', bg: 'bg-[#50CD89]/8',   text: 'text-[#50CD89]', badge: 'emerald' },
  amber:   { border: 'border-[#009EF7]/45', bg: 'bg-[#009EF7]/12',  text: 'text-[#009EF7]', badge: 'orange' },
}

const NODE_ICONS: Record<string, typeof Layers> = {
  events:      Sparkles,
  kafka:       Radio,
  hdfs:        HardDrive,
  'spark-etl': Cpu,
  'spark-ml':  Layers,
  'serving-db':Database,
  fastapi:     Server,
  nextjs:      Monitor,
}

export function InteractiveArchitecture() {
  const [selectedId, setSelectedId] = useState<string>('spark-ml')
  const [activeV, setActiveV] = useState<string>('Volume')

  const { data: healthData, isError: healthErr } = useQuery({
    queryKey: ['public-system-health'],
    queryFn: () => systemApi.health().then((r) => r.data),
    retry: false,
    refetchInterval: 30_000,
  })

  const services: Array<{ name: string; status: string; latency_ms?: number; details?: string }> =
    healthData?.services || []

  const getLiveServiceStatus = (serviceKey?: string) => {
    if (!serviceKey) return { status: 'local-app', label: 'Client / Code Module' }
    if (healthErr || services.length === 0) {
      return { status: 'unreachable', label: 'API Unreachable (Probe Offline)' }
    }
    const found = services.find((s) =>
      s.name.toLowerCase().includes(serviceKey.toLowerCase()) ||
      (serviceKey === 'PostgreSQL' && s.name.toLowerCase().includes('sqlite'))
    )
    if (!found) return { status: 'offline', label: 'Not Reported' }
    return {
      status: found.status,
      label: found.status === 'online' ? `Online (${found.latency_ms ?? 0}ms)` : found.details || 'Offline',
    }
  }

  const selectedNode = ARCHITECTURE_NODES.find((n) => n.id === selectedId) || ARCHITECTURE_NODES[0]
  const selectedStatus = getLiveServiceStatus(selectedNode.serviceKey)
  const selectedStyle = ACCENT_STYLES[selectedNode.accent]

  const currentV = BIG_DATA_5VS.find((item) => item.v === activeV) || BIG_DATA_5VS[0]
  const vStyle = ACCENT_STYLES[currentV.accent]

  return (
    <div className="space-y-10">
      {/* 1. Interactive 8-Stage End-to-End Pipeline */}
      <section aria-labelledby="arch-pipeline-heading" className="space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <Badge variant="orange" className="mb-2">Interactive Architecture Explorer</Badge>
            <h2 id="arch-pipeline-heading" className="text-xl font-bold text-white tracking-tight">
              End-to-End Big Data Pipeline
            </h2>
            <p className="text-xs text-[#92929F] mt-1">
              Select any stage below to inspect its role, inputs/outputs, codebase modules, and live vs intended runtime status.
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <StatusDot status={healthErr ? 'offline' : services.length ? 'online' : 'idle'} />
            <span className="text-[#92929F]">
              {healthErr
                ? 'FastAPI (:8000) offline — showing architectural blueprint'
                : services.length
                ? 'Live FastAPI health telemetry connected'
                : 'Checking FastAPI telemetry…'}
            </span>
          </div>
        </div>

        {/* Selectable horizontal pipeline flow */}
        <Card elevated className="p-4 sm:p-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {ARCHITECTURE_NODES.map((node) => {
              const Icon = NODE_ICONS[node.id] || Layers
              const st = ACCENT_STYLES[node.accent]
              const isSelected = node.id === selectedNode.id
              const live = getLiveServiceStatus(node.serviceKey)

              return (
                <button
                  key={node.id}
                  type="button"
                  aria-pressed={isSelected}
                  onClick={() => setSelectedId(node.id)}
                  className={`text-left p-3.5 rounded-xl border transition-all duration-150 relative group ${
                    isSelected
                      ? `${st.bg} ${st.border} shadow-sm`
                      : 'bg-[#1B1B29] border-[#2B2B40] hover:border-[#009EF7]/35 hover:bg-[#1E1E2D]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className="text-xs font-mono text-[#7E8299]">0{node.order} · {node.layer}</span>
                    <Icon size={15} className={isSelected ? st.text : 'text-[#7E8299]'} aria-hidden="true" />
                  </div>
                  <p className="text-sm font-semibold text-white leading-snug">{node.shortLabel}</p>
                  <p className="text-xs text-[#7E8299] line-clamp-1 mt-0.5">{node.title}</p>
                  <div className="mt-2.5 flex items-center gap-1.5">
                    <StatusDot
                      status={
                        live.status === 'online'
                          ? 'online'
                          : live.status === 'local-app'
                          ? 'online'
                          : 'idle'
                      }
                    />
                    <span className="text-xs text-[#92929F] truncate">{live.label}</span>
                  </div>
                </button>
              )
            })}
          </div>

          {/* Selected Node Detail Inspector */}
          <div className="mt-5 pt-5 border-t border-[#2B2B40] grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="lg:col-span-2 space-y-3">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant={selectedStyle.badge}>Stage 0{selectedNode.order} · {selectedNode.layer}</Badge>
                <Badge variant={selectedStatus.status === 'online' ? 'emerald' : 'gray'}>
                  {selectedStatus.label}
                </Badge>
              </div>
              <h3 className="text-lg font-bold text-white">{selectedNode.title}</h3>
              <p className="text-sm text-[#92929F] leading-relaxed">{selectedNode.role}</p>
              <div className="rounded-xl p-3.5 bg-[#1B1B29] border border-[#2B2B40]">
                <p className="text-xs uppercase tracking-wider font-semibold text-[#009EF7] mb-1">
                  Cluster Topology vs Local Serving Runtime
                </p>
                <p className="text-xs text-[#92929F] leading-relaxed">{selectedNode.intendedVsLocal}</p>
              </div>
            </div>

            <div className="space-y-3">
              <div className="rounded-xl p-3.5 bg-[#1B1B29] border border-[#2B2B40]">
                <p className="text-xs uppercase tracking-wider text-[#7E8299] font-semibold mb-1.5">Inputs</p>
                <ul className="space-y-1 text-xs text-[#92929F]">
                  {selectedNode.inputs.map((inp) => (
                    <li key={inp} className="flex items-start gap-1.5">
                      <ArrowRight size={12} className="text-[#009EF7] mt-0.5 flex-shrink-0" aria-hidden="true" />
                      <span>{inp}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="rounded-xl p-3.5 bg-[#1B1B29] border border-[#2B2B40]">
                <p className="text-xs uppercase tracking-wider text-[#7E8299] font-semibold mb-1.5">Outputs</p>
                <ul className="space-y-1 text-xs text-[#92929F]">
                  {selectedNode.outputs.map((out) => (
                    <li key={out} className="flex items-start gap-1.5">
                      <CheckCircle2 size={12} className="text-[#50CD89] mt-0.5 flex-shrink-0" aria-hidden="true" />
                      <span>{out}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="rounded-xl p-3.5 bg-[#1B1B29] border border-[#2B2B40]">
                <p className="text-xs uppercase tracking-wider text-[#7E8299] font-semibold mb-1.5">
                  Project Modules & Services
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {selectedNode.modules.map((mod) => (
                    <code
                      key={mod}
                      className="text-xs font-mono px-2 py-0.5 rounded bg-[#1E1E2D] border border-[#2B2B40] text-[#009EF7] break-all"
                    >
                      {mod}
                    </code>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </Card>
      </section>

      {/* 2. Big Data 5Vs Matrix */}
      <section aria-labelledby="five-vs-heading" className="space-y-4">
        <div>
          <Badge variant="violet" className="mb-2">Big Data Engineering Foundations</Badge>
          <h2 id="five-vs-heading" className="text-xl font-bold text-white tracking-tight">
            The 5Vs of Big Data in BigData Commerce
          </h2>
          <p className="text-xs text-[#92929F] mt-1">
            Each V maps directly to implemented pipeline presets, Kafka streaming windows, Spark cleaning stages, and ML models.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-4 flex flex-col gap-2">
            {BIG_DATA_5VS.map((item) => {
              const st = ACCENT_STYLES[item.accent]
              const selected = item.v === currentV.v
              return (
                <button
                  key={item.v}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => setActiveV(item.v)}
                  className={`p-3.5 rounded-xl border text-left transition-all ${
                    selected
                      ? `${st.bg} ${st.border}`
                      : 'bg-[#1E1E2D] border-[#2B2B40] hover:border-[#009EF7]/35'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className={`text-sm font-bold ${selected ? st.text : 'text-white'}`}>{item.v}</span>
                    <ArrowRight size={14} className={selected ? st.text : 'text-[#7E8299]'} aria-hidden="true" />
                  </div>
                  <p className="text-xs text-[#92929F] mt-1 line-clamp-1">{item.headline}</p>
                </button>
              )
            })}
          </div>

          <Card elevated className="lg:col-span-8 p-6 flex flex-col justify-between space-y-5">
            <div className="space-y-3">
              <Badge variant={vStyle.badge}>{currentV.v}</Badge>
              <h3 className="text-lg font-bold text-white">{currentV.headline}</h3>
              <p className="text-sm text-[#92929F] leading-relaxed">{currentV.summary}</p>
            </div>
            <div className="space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#7E8299]">
                Project-Specific Implementation
              </p>
              <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                {currentV.projectEvidence.map((ev) => (
                  <li
                    key={ev}
                    className="p-3 rounded-xl bg-[#1B1B29] border border-[#2B2B40] text-xs text-[#92929F] leading-relaxed"
                  >
                    {ev}
                  </li>
                ))}
              </ul>
            </div>
          </Card>
        </div>
      </section>

      {/* 3. Intended Architecture vs Running Services + Event Weights */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-5 space-y-4">
          <div>
            <h3 className="text-sm font-bold text-white">Runtime Truth: Intended vs Observed Services</h3>
            <p className="text-xs text-[#7E8299] mt-0.5">
              Live probe against <code className="font-mono text-[#009EF7]">GET /api/v1/system/health</code>
            </p>
          </div>
          <DataTableRegion caption="Intended architecture vs live service availability" captionId="runtime-truth-cap">
            <thead>
              <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                <th scope="col" className="py-2 pr-3 font-semibold">Component</th>
                <th scope="col" className="py-2 pr-3 font-semibold">Intended Role</th>
                <th scope="col" className="py-2 font-semibold">Live Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#2B2B40]">
              {[
                { name: 'Next.js Frontend (:3000)', role: 'Analytics & Dashboard UI', forcedStatus: 'online' },
                { name: 'FastAPI Backend (:8000)', role: 'REST API + SSE + WebSocket', key: 'Backend API' },
                { name: 'PostgreSQL / SQLite', role: 'Serving DB & Metrics Store', key: 'PostgreSQL' },
                { name: 'Redis (:6379)', role: 'Recs cache + pub/sub', key: 'Redis' },
                { name: 'Apache Kafka (:9092)', role: 'Real-time topic ingestion', key: 'Kafka' },
                { name: 'Hadoop HDFS (:9870)', role: 'Partitioned Parquet data lake', key: 'HDFS' },
                { name: 'Apache Spark (:8080)', role: 'Distributed ETL & MLlib', key: 'Spark' },
              ].map((row) => {
                const status = row.forcedStatus
                  ? { status: 'online', label: 'Running (This App)' }
                  : getLiveServiceStatus(row.key)
                const isUp = status.status === 'online'
                return (
                  <tr key={row.name}>
                    <td className="py-2.5 pr-3 font-medium text-white">{row.name}</td>
                    <td className="py-2.5 pr-3 text-[#92929F]">{row.role}</td>
                    <td className="py-2.5">
                      <span
                        className={`inline-flex items-center gap-1.5 text-xs font-medium ${
                          isUp ? 'text-[#50CD89]' : 'text-[#FFC700]'
                        }`}
                      >
                        {isUp ? (
                          <CheckCircle2 size={12} aria-hidden="true" />
                        ) : (
                          <AlertCircle size={12} aria-hidden="true" />
                        )}
                        {status.label}
                      </span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </DataTableRegion>
        </Card>

        <Card className="p-5 space-y-4">
          <div>
            <h3 className="text-sm font-bold text-white">Variety & ALS Implicit Weights (8 Event Types)</h3>
            <p className="text-xs text-[#7E8299] mt-0.5">
              Documented weights from <code className="font-mono text-[#009EF7]">data/schemas/schema.py</code> & README
            </p>
          </div>
          <DataTableRegion caption="Documented implicit feedback event interaction weights" captionId="event-weights-cap">
            <thead>
              <tr className="border-b border-[#2B2B40] text-[#7E8299]">
                <th scope="col" className="py-2 pr-3 font-semibold">Event Type</th>
                <th scope="col" className="py-2 pr-3 font-semibold">Weight</th>
                <th scope="col" className="py-2 pr-3 font-semibold">10M Report Share</th>
                <th scope="col" className="py-2 font-semibold">Meaning</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#2B2B40]">
              {DOCUMENTED_INTERACTION_WEIGHTS.map((ev) => (
                <tr key={ev.event}>
                  <td className="py-2 pr-3 font-mono text-[#009EF7] font-medium">{ev.event}</td>
                  <td className="py-2 pr-3 font-mono tabular text-white font-semibold">{ev.weight.toFixed(1)}</td>
                  <td className="py-2 pr-3 tabular text-[#92929F]">{ev.shareReport10M}</td>
                  <td className="py-2 text-[#92929F]">{ev.desc}</td>
                </tr>
              ))}
            </tbody>
          </DataTableRegion>
        </Card>
      </div>
    </div>
  )
}
