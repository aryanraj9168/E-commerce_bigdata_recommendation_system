'use client'
import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { streamingApi, API_BASE_URL } from '@/lib/api'
import { SNAPSHOT } from '@/data/snapshotClient'
import { usePresentationStore } from '@/store/presentation'
import { formatCurrency, formatNumber, EVENT_COLORS, tooltipStyle, axisStyle } from '@/lib/utils'
import { Card, Badge, EmptyState, SectionHeader, Button, Takeaway } from '@/components/ui/index'
import { PresentationBanner } from '@/components/ui/PresentationBanner'
import { Topbar } from '@/components/layout/Topbar'
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { Zap, Users, DollarSign, ShoppingCart, WifiOff, Play, Square, Radio } from 'lucide-react'

interface LiveEvent {
  event_id?: string
  event_type: string
  user_id: string
  product_name?: string
  category?: string
  price?: number | null
  revenue?: number | null
  device?: string
  region?: string
  timestamp?: string
}

const DEMO_EVENT_TYPES = ['view', 'click', 'cart_add', 'purchase', 'search', 'wishlist']

export default function RealtimePage() {
  usePresentationStore()
  const [events, setEvents] = useState<LiveEvent[]>([])
  const [epsHistory, setEpsHistory] = useState<{ t: string; eps: number; rev: number }[]>([])
  const [sseConnected, setSseConnected] = useState(false)
  const [demoReplayActive, setDemoReplayActive] = useState(false)
  const [demoFeed, setDemoFeed] = useState<LiveEvent[]>([])
  const [demoSeries, setDemoSeries] = useState<{ t: string; eps: number }[]>([])

  const statusQ = useQuery({
    queryKey: ['streaming', 'status'],
    queryFn: () => streamingApi.status().then((r) => r.data),
    refetchInterval: 5000,
    retry: false,
  })

  const trendingQ = useQuery({
    queryKey: ['streaming', 'trending'],
    queryFn: () => streamingApi.trending(12).then((r) => r.data),
    refetchInterval: 10000,
    retry: false,
  })

  const feedQ = useQuery({
    queryKey: ['streaming', 'event-feed'],
    queryFn: () => streamingApi.eventFeed(25).then((r) => r.data),
    refetchInterval: 10000,
    retry: false,
  })

  const apiOnline = !statusQ.isError && statusQ.data !== undefined
  const kafkaConnected = apiOnline && Boolean(statusQ.data?.kafka_connected)
  const sparkConnected = apiOnline && Boolean(statusQ.data?.spark_streaming_connected)

  useEffect(() => {
    if (feedQ.data?.data?.length && events.length === 0) {
      setEvents(feedQ.data.data)
    }
  }, [feedQ.data, events.length])

  useEffect(() => {
    if (statusQ.data && epsHistory.length === 0) {
      const base = Number(statusQ.data.events_per_second || 26.4)
      const rev = Number(statusQ.data.revenue_per_minute || 185.0)
      const now = Date.now()
      const seed = Array.from({ length: 12 }, (_, idx) => {
        const dt = new Date(now - (11 - idx) * 5000)
        const offset = ((idx % 4) - 1.5) * 1.4
        return {
          t: dt.toLocaleTimeString('en', {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false,
          }),
          eps: Number(Math.max(5, base + offset).toFixed(1)),
          rev,
        }
      })
      setEpsHistory(seed)
    }
  }, [statusQ.data, epsHistory.length])

  // Live SSE subscriptions whenever FastAPI backend is reachable
  useEffect(() => {
    if (!apiOnline) {
      setSseConnected(false)
      return
    }
    let esMetrics: EventSource | undefined
    let esEvents: EventSource | undefined

    try {
      esMetrics = new EventSource(`${API_BASE_URL}/api/v1/streaming/sse/metrics`)
      esMetrics.onopen = () => setSseConnected(true)
      esMetrics.onerror = () => setSseConnected(false)
      esMetrics.onmessage = (e) => {
        try {
          const d = JSON.parse(e.data)
          setEpsHistory((prev) =>
            [
              ...prev,
              {
                t: new Date().toLocaleTimeString('en', {
                  hour: '2-digit',
                  minute: '2-digit',
                  second: '2-digit',
                  hour12: false,
                }),
                eps: d.events_per_second || 0,
                rev: d.revenue_per_minute || 0,
              },
            ].slice(-40)
          )
        } catch { }
      }

      esEvents = new EventSource(`${API_BASE_URL}/api/v1/streaming/sse/events`)
      esEvents.onmessage = (e) => {
        try {
          setEvents((prev) => [JSON.parse(e.data), ...prev].slice(0, 120))
        } catch { }
      }
    } catch { }

    return () => {
      try {
        esMetrics?.close()
        esEvents?.close()
      } catch { }
    }
  }, [apiOnline])

  // Explicitly labeled Demo Replay using archived snapshot transactions
  useEffect(() => {
    if (!demoReplayActive) return
    let idx = 0
    const samples = SNAPSHOT.recentEventsSample

    const pushSample = () => {
      const sample = samples[idx % samples.length]
      const etype = DEMO_EVENT_TYPES[idx % DEMO_EVENT_TYPES.length]
      const nowStr = new Date().toLocaleTimeString('en', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: false,
      })
      const evt: LiveEvent = {
        event_id: `DEMO_${idx}`,
        event_type: etype,
        user_id: sample.user_id,
        product_name: sample.product_name,
        category: sample.category,
        price: etype === 'purchase' ? sample.price : null,
        revenue: etype === 'purchase' ? sample.price : null,
        device: sample.device,
        region: sample.region,
        timestamp: sample.timestamp,
      }
      setDemoFeed((prev) => [evt, ...prev].slice(0, 50))
      setDemoSeries((prev) =>
        [...prev, { t: nowStr, eps: Number((3.8 + (idx % 4) * 0.7).toFixed(1)) }].slice(-25)
      )
      idx++
    }

    pushSample()
    const timer = setInterval(pushSample, 1800)
    return () => clearInterval(timer)
  }, [demoReplayActive])

  const s = apiOnline ? statusQ.data : null
  const tt = tooltipStyle()

  const activeEvents = apiOnline && events.length > 0 ? events : demoReplayActive ? demoFeed : []
  const activeSeries = apiOnline && epsHistory.length > 0 ? epsHistory : demoReplayActive ? demoSeries : []

  const trendingItems =
    apiOnline && trendingQ.data?.data?.length
      ? trendingQ.data.data
      : SNAPSHOT.topProducts.data.slice(0, 8).map((p) => ({
        product_id: p.product_id,
        product_name: p.name,
        category: p.category,
        trend_score: Math.round(Number(p.revenue) / 1000),
      }))

  const metrics = [
    {
      label: 'Events/sec',
      value: kafkaConnected ? (s?.events_per_second || 0).toFixed(1) : demoReplayActive ? (demoSeries.at(-1)?.eps ?? 0).toFixed(1) : '0.0',
      icon: Zap,
      color: '#FFC700',
    },
    {
      label: 'Active Users',
      value: kafkaConnected ? formatNumber(s?.active_users || 0) : '0',
      icon: Users,
      color: '#009EF7',
    },
    {
      label: 'Revenue/min',
      value: kafkaConnected ? formatCurrency(s?.revenue_per_minute || 0, true) : '$0',
      icon: DollarSign,
      color: '#50CD89',
    },
    {
      label: 'Purchases/min',
      value: kafkaConnected ? String(Math.round(s?.purchases_per_minute || 0)) : '0',
      icon: ShoppingCart,
      color: '#7239EA',
    },
  ]

  return (
    <div>
      <Topbar title="Real-Time Stream" subtitle="Apache Kafka → Spark Structured Streaming → Redis Pub/Sub → FastAPI SSE" />
      <div className="p-4 sm:p-6 space-y-5">
        <Takeaway tone={kafkaConnected ? 'positive' : 'attention'}>
          <strong>Main takeaway:</strong> In production Docker mode, 8 Kafka topics feed Spark Structured Streaming (10s micro-batches, 2-min watermark) into Redis pub/sub and FastAPI SSE/WebSocket endpoints. When Kafka is offline locally, live counters stay honestly at zero unless you explicitly launch the labeled <strong>Demo Replay</strong> below.
        </Takeaway>

        <PresentationBanner
          usingSnapshot={statusQ.isError}
          apiOffline={statusQ.isError}
          onRetry={() => statusQ.refetch()}
        />

        {/* Truthful Status Banner */}
        <Card className="px-4 py-3 flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-2">
            {kafkaConnected ? (
              <>
                <span className="live-dot" aria-hidden="true" />
                <span className="text-xs font-semibold text-[#50CD89]">Kafka Connected</span>
              </>
            ) : (
              <>
                <WifiOff size={14} className="text-[#7E8299]" aria-hidden="true" />
                <span className="text-xs font-medium text-[#92929F]">Kafka Offline</span>
              </>
            )}
          </div>

          <div className="h-3.5 w-px bg-[#1E1E2D]/12" aria-hidden="true" />

          <div className="flex items-center gap-2">
            {sparkConnected && kafkaConnected ? (
              <>
                <span className="live-dot" aria-hidden="true" />
                <span className="text-xs font-semibold text-[#50CD89]">Spark Streaming Active</span>
              </>
            ) : (
              <>
                <Radio size={13} className="text-[#7E8299]" aria-hidden="true" />
                <span className="text-xs text-[#92929F]">Spark Streaming Offline</span>
              </>
            )}
          </div>

          {sseConnected && kafkaConnected && (
            <Badge variant="emerald">SSE Connected</Badge>
          )}

          {!kafkaConnected && (
            <div className="sm:ml-auto flex flex-wrap items-center gap-2">
              {demoReplayActive && <Badge variant="amber">Sample Event Replay</Badge>}
              <Button
                size="sm"
                variant={demoReplayActive ? 'danger' : 'primary'}
                onClick={() => {
                  if (demoReplayActive) {
                    setDemoReplayActive(false)
                  } else {
                    setDemoFeed([])
                    setDemoSeries([])
                    setDemoReplayActive(true)
                  }
                }}
              >
                {demoReplayActive ? (
                  <>
                    <Square size={12} aria-hidden="true" /> Stop Replay
                  </>
                ) : (
                  <>
                    <Play size={12} aria-hidden="true" /> Simulate Sample Replay
                  </>
                )}
              </Button>
            </div>
          )}
        </Card>

        {/* Architecture Note */}
        <Card className="p-4 border-[#2B2B40] bg-[#1B1B29]">
          <p className="text-xs text-[#92929F] leading-relaxed">
            <strong className="text-white">Streaming Pipeline Design:</strong>{' '}
            <code className="font-mono text-[#009EF7]">kafka/producer/event_producer.py</code> publishes JSON interactions across 4 Kafka topics (<code className="font-mono">ecommerce-events</code>, <code className="font-mono">purchase-events</code>, <code className="font-mono">click-events</code>, <code className="font-mono">search-events</code>).{' '}
            <code className="font-mono text-[#009EF7]">bigdata/streaming/streaming_job.py</code> processes 10s/1m/5m/10m micro-batch windows into Redis pub/sub, consumed by FastAPI SSE & WebSockets. Live metrics require Kafka, Spark Streaming, Redis, and FastAPI to be running.
          </p>
        </Card>

        {/* Metrics */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          {metrics.map(({ label, value, icon: Icon, color }) => (
            <Card key={label} className="p-4">
              <div className="flex items-center justify-between mb-2.5">
                <p className="text-xs text-[rgb(var(--text-tertiary))] uppercase tracking-wider font-medium">
                  {label}
                </p>
                <Icon size={15} style={{ color }} aria-hidden="true" />
              </div>
              <p className="text-2xl font-bold tabular" style={{ color }}>
                {value}
              </p>
              {!kafkaConnected && (
                <p className="text-xs text-[#7E8299] mt-1">
                  {demoReplayActive && label === 'Events/sec' ? 'Sample replay pace' : apiOnline ? 'FastAPI telemetry' : 'Kafka offline'}
                </p>
              )}
            </Card>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <Card className="p-5">
            <SectionHeader
              title="Events / Second"
              description={kafkaConnected ? 'Live Kafka throughput' : demoReplayActive ? 'Sample event replay rate (offline mode)' : 'Awaiting live Kafka stream'}
              className="mb-4"
            />
            {activeSeries.length > 0 ? (
              <ResponsiveContainer width="100%" height={180}>
                <AreaChart data={activeSeries}>
                  <defs>
                    <linearGradient id="epsG" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#FFC700" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#FFC700" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="2 4" stroke="rgba(255, 255, 255, 0.06)" />
                  <XAxis dataKey="t" {...axisStyle()} interval={4} />
                  <YAxis {...axisStyle()} />
                  <Tooltip {...tt} formatter={(v: number) => [Number(v).toFixed(1), 'ev/s']} />
                  <Area type="monotone" dataKey="eps" stroke="#FFC700" strokeWidth={2} fill="url(#epsG)" dot={false} />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <EmptyState
                title="Stream Disconnected"
                description="Start Kafka + Spark Streaming for live metrics, or toggle Simulate Sample Replay above."
              />
            )}
          </Card>

          <Card className="p-5">
            <SectionHeader
              title="Trending Products"
              description={kafkaConnected ? '10-min sliding window · weighted interaction score' : apiOnline ? 'Ranked catalog interactions via FastAPI' : 'Top catalog products (cached)'}
              action={<Badge variant={kafkaConnected ? 'emerald' : apiOnline ? 'cyan' : 'gray'}>{kafkaConnected ? 'LIVE' : apiOnline ? 'API LIVE' : 'SAMPLE DATA'}</Badge>}
              className="mb-4"
            />
            <div className="space-y-2.5 max-h-[180px] overflow-y-auto pr-1">
              {trendingItems.map(
                (
                  p: { product_id: string; product_name?: string; category?: string; trend_score?: number },
                  i: number
                ) => (
                  <div key={`${p.product_id}-${i}`} className="flex items-center gap-3">
                    <span className="text-xs text-[#7E8299] w-5 text-right tabular">{i + 1}</span>
                    <div className="flex-1 min-w-0">
                      <p className="text-xs text-white truncate font-medium">{p.product_name || p.product_id}</p>
                      <p className="text-xs text-[#7E8299]">{p.category}</p>
                    </div>
                    <span className="text-xs font-mono tabular text-[#FFC700]">
                      {Number(p.trend_score || 0).toFixed(0)}
                    </span>
                  </div>
                )
              )}
            </div>
          </Card>
        </div>

        {/* Event Feed */}
        <Card className="p-5 space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            {kafkaConnected ? (
              <span className="live-dot" aria-hidden="true" />
            ) : (
              <Radio size={14} className="text-[#7E8299]" aria-hidden="true" />
            )}
            <p className="text-sm font-semibold text-white">
              {kafkaConnected ? 'Live Kafka Event Feed' : demoReplayActive ? 'Sample Event Replay Feed' : 'Event Feed (Offline)'}
            </p>
            <Badge variant={kafkaConnected ? 'emerald' : demoReplayActive ? 'amber' : 'gray'} className="ml-auto">
              {activeEvents.length} buffered
            </Badge>
          </div>

          <div className="space-y-0 max-h-[320px] overflow-y-auto">
            {activeEvents.length > 0 ? (
              activeEvents.map((ev, i) => (
                <div
                  key={`${ev.event_id || i}-${i}`}
                  className="flex flex-wrap sm:flex-nowrap items-center gap-3 py-2.5 border-b border-[#2B2B40] last:border-0 hover:bg-white/[0.03] transition-colors"
                >
                  <span className="text-xs text-[#7E8299] font-mono tabular flex-shrink-0 w-20">
                    {ev.timestamp ? new Date(ev.timestamp).toLocaleTimeString('en', { hour12: false }) : '—'}
                  </span>
                  <span
                    className="flex-shrink-0 px-2 py-0.5 rounded text-xs font-semibold"
                    style={{
                      background: `${EVENT_COLORS[ev.event_type] || '#64748b'}20`,
                      color: EVENT_COLORS[ev.event_type] || '#A1A5B7',
                      border: `1px solid ${EVENT_COLORS[ev.event_type] || '#64748b'}40`,
                    }}
                  >
                    {ev.event_type?.toUpperCase()}
                  </span>
                  <span className="text-xs text-[#009EF7] flex-shrink-0 font-mono">{ev.user_id}</span>
                  <span className="text-xs text-[#A1A5B7] flex-1 truncate">
                    {ev.event_type === 'purchase'
                      ? `→ ${ev.product_name || 'product'} · ${formatCurrency(Number(ev.price || ev.revenue || 0))}`
                      : ev.event_type === 'view'
                        ? `viewed ${ev.product_name || ev.category || 'product'}`
                        : ev.event_type === 'cart_add'
                          ? `added ${ev.product_name || 'product'} to cart`
                          : ev.product_name || ev.category || ''}
                  </span>
                  {ev.region && <span className="text-xs text-[#7E8299] flex-shrink-0">{ev.region}</span>}
                </div>
              ))
            ) : (
              <EmptyState
                title="No live Kafka events connected"
                description="Run make streaming-start with Docker Kafka + Spark Streaming active, or click Simulate Sample Replay above."
              />
            )}
          </div>
        </Card>
      </div>
    </div>
  )
}
