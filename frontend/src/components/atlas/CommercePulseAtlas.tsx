'use client'
import { useState } from 'react'
import Link from 'next/link'
import { formatCurrency, formatNumber, formatPercent } from '@/lib/utils'
import { Badge, Button, Card } from '@/components/ui/index'
import {
  ShoppingBag, Radio, Cpu, Sparkles, BarChart3, PieChart,
  ArrowRight, Play, Pause
} from 'lucide-react'

export interface AtlasProps {
  totalEvents: number
  totalUsers: number
  totalProducts: number
  totalRevenue: number
  totalOrders: number
  conversionRate: number
  segmentedUsers: number
  clusterCount: number
  silhouetteScore: number
  alsNdcg: number
  alsModelId: string
  qualityScore: number
  kafkaConnected: boolean
  apiLive: boolean
  snapshotTimestamp: string
}

export function CommercePulseAtlas({
  totalEvents,
  totalUsers,
  totalProducts,
  totalRevenue,
  totalOrders,
  conversionRate,
  segmentedUsers,
  clusterCount,
  silhouetteScore,
  alsNdcg,
  qualityScore,
  kafkaConnected,
}: AtlasProps) {
  const [selectedId, setSelectedId] = useState<string>('recommendations')
  const [previewPath, setPreviewPath] = useState(false)

  const stages = [
    {
      id: 'activity',
      step: '1 · Storefront',
      title: 'Shopper Clickstream',
      accent: '#009EF7',
      icon: ShoppingBag,
      metric: `${formatNumber(totalEvents)} events`,
      sub: `${formatNumber(totalUsers)} users · ${formatNumber(totalProducts)} SKUs`,
      summary: 'Captures views, searches, clicks, wishlists, cart updates, reviews, and purchases across 12 retail departments.',
      module: 'bigdata/utils/demo_data_generator.py',
      href: '/dashboard/products',
      cta: 'View Products',
    },
    {
      id: 'ingestion',
      step: '2 · Ingestion',
      title: 'Kafka & HDFS Lake',
      accent: '#3E97FF',
      icon: Radio,
      metric: kafkaConnected ? 'Kafka Live' : 'Batch Loaded',
      sub: '8 topics · Parquet lake',
      summary: 'Streams events through 8 Kafka topics and stores partitioned Snappy Parquet files on Hadoop HDFS.',
      module: 'bigdata/spark/ingestion_job.py',
      href: '/dashboard/realtime',
      cta: 'Open Stream',
    },
    {
      id: 'spark',
      step: '3 · Spark Engine',
      title: 'Cleaning & RFM Matrix',
      accent: '#7239EA',
      icon: Cpu,
      metric: `${qualityScore.toFixed(0)}% quality`,
      sub: '10 RFM features',
      summary: 'Deduplicates records, validates prices and timestamps, and builds standardized user RFM and interaction matrices.',
      module: 'bigdata/spark/feature_engineering_job.py',
      href: '/dashboard/quality',
      cta: 'Data Quality',
    },
    {
      id: 'recommendations',
      step: '4 · Personalization',
      title: 'ALS Recommendations',
      accent: '#A855F7',
      icon: Sparkles,
      metric: `NDCG ${alsNdcg.toFixed(3)}`,
      sub: 'Top-K + Cold-Start',
      summary: 'Spark MLlib Alternating Least Squares ranks personalized products per shopper with cold-start bestseller fallback.',
      module: 'bigdata/ml/recommendation_job.py',
      href: '/dashboard/recommendations',
      cta: 'Try Recs',
    },
    {
      id: 'analytics',
      step: '5 · Intelligence',
      title: 'Spark SQL Analytics',
      accent: '#50CD89',
      icon: BarChart3,
      metric: formatCurrency(totalRevenue, true),
      sub: `${formatNumber(totalOrders)} orders (${formatPercent(conversionRate, 1)})`,
      summary: 'Pre-aggregates daily, monthly, and hourly sales, 12 category shares, 5-stage checkout funnel, and CLV tiers.',
      module: 'bigdata/analytics/sales_analytics_job.py',
      href: '/dashboard/analytics',
      cta: 'Sales Analytics',
    },
    {
      id: 'segments',
      step: '6 · Cohorts',
      title: 'K-Means Segments',
      accent: '#FFC700',
      icon: PieChart,
      metric: `${formatNumber(segmentedUsers)} shoppers`,
      sub: `K=${clusterCount} · Sil ${silhouetteScore.toFixed(2)}`,
      summary: 'Clusters shoppers across 10 standardized RFM dimensions into Bargain Hunters and High-Value Champions.',
      module: 'bigdata/ml/segmentation_job.py',
      href: '/dashboard/segments',
      cta: 'Buyer Segments',
    },
  ]

  const active = stages.find((s) => s.id === selectedId) || stages[3]

  return (
    <Card className="p-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base sm:text-lg font-bold text-white tracking-tight">
            Commerce Pulse Atlas · Data Pipeline Flow
          </h2>
          <p className="text-xs text-[#7E8299] mt-0.5">
            Select any stage to inspect its role in the pipeline
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Badge variant={kafkaConnected ? 'emerald' : 'gray'}>
            {kafkaConnected ? 'Kafka Live' : 'Snapshot Mode'}
          </Badge>
          {!kafkaConnected && (
            <button
              type="button"
              onClick={() => setPreviewPath((v) => !v)}
              aria-pressed={previewPath}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#26273B] hover:bg-[#323248] text-xs font-medium text-[#A1A5B7] hover:text-white transition-colors"
            >
              {previewPath ? <Pause size={12} /> : <Play size={12} />}
              {previewPath ? 'Pause' : 'Preview Flow'}
            </button>
          )}
        </div>
      </div>

      {/* 6 Compact Stage Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
        {stages.map((s) => {
          const Icon = s.icon
          const isSel = s.id === selectedId
          return (
            <button
              key={s.id}
              type="button"
              aria-pressed={isSel}
              onClick={() => setSelectedId(s.id)}
              className={`text-left rounded-xl p-3.5 border transition-all ${
                isSel
                  ? 'border-[#009EF7] bg-[#212E48]/45'
                  : 'border-[#2B2B40] bg-[#1B1B29] hover:border-[#3F4254]'
              }`}
            >
              <div className="flex items-center justify-between gap-2 mb-2">
                <span
                  className="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0"
                  style={{ background: `${s.accent}18` }}
                >
                  <Icon size={15} style={{ color: s.accent }} />
                </span>
                <span className="text-[11px] font-mono text-[#7E8299]">{s.step.split(' ')[0]}</span>
              </div>
              <p className="text-sm font-bold text-white truncate">{s.title}</p>
              <p className="text-xs font-mono font-semibold mt-1" style={{ color: s.accent }}>
                {s.metric}
              </p>
              <p className="text-xs text-[#7E8299] truncate mt-0.5">{s.sub}</p>
            </button>
          )
        })}
      </div>

      {/* Compact Single-Row Stage Detail Bar */}
      <div className="rounded-xl px-4 py-3 bg-[#1B1B29] border border-[#2B2B40] flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-0.5 max-w-3xl">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-sm font-bold text-white">{active.title}</span>
            <span className="text-xs font-mono text-[#009EF7]">{active.module}</span>
          </div>
          <p className="text-xs text-[#A1A5B7]">{active.summary}</p>
        </div>

        <Link href={active.href}>
          <Button variant="primary" size="sm">
            {active.cta}
            <ArrowRight size={13} />
          </Button>
        </Link>
      </div>
    </Card>
  )
}
