'use client'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { motion } from 'framer-motion'
import { PublicNavbar } from '@/components/layout/PublicNavbar'
import { HeroDataFlowGraphic } from '@/components/brand/HeroDataFlowGraphic'
import { Card, Badge, Button, ZoneBanner, type CardAccent } from '@/components/ui/index'
import { usePresentationStore } from '@/store/presentation'
import { SNAPSHOT } from '@/data/snapshotClient'
import {
  Sparkles, Users, BarChart3, Radio, ArrowRight, LayoutDashboard,
  Layers, FlaskConical, ShieldCheck, Database, Compass
} from 'lucide-react'
import { useTourStore } from '@/store/tour'

const PILLARS: Array<{
  title: string
  question: string
  icon: typeof Sparkles
  accent: string
  cardAccent: CardAccent
  bg: string
  summary: string
  href: string
}> = [
  {
    title: 'ALS Recommendations',
    question: 'What should each customer see next?',
    icon: Sparkles,
    accent: 'text-[#A855F7]',
    cardAccent: 'violet',
    bg: 'bg-violet-400/15 border-violet-500/25',
    summary: 'Implicit-feedback matrix factorization across 8 weighted signals (view 1.0 → purchase 5.0), live category affinity, segment peer co-purchase, and popularity cold-start.',
    href: '/dashboard/recommendations',
  },
  {
    title: 'K-Means Customer Segments',
    question: 'Who are our highest-value buyer cohorts?',
    icon: Users,
    accent: 'text-[#F1416C]',
    cardAccent: 'rose',
    bg: 'bg-rose-400/15 border-rose-500/25',
    summary: 'StandardScaler normalization + K-Means behavioral clustering over 10 RFM & engagement dimensions across 8,000 segmented shopper profiles.',
    href: '/dashboard/segments',
  },
  {
    title: 'Spark SQL Analytics',
    question: 'Where, when, and why do orders convert?',
    icon: BarChart3,
    accent: 'text-[#50CD89]',
    cardAccent: 'emerald',
    bg: 'bg-emerald-400/15 border-emerald-500/25',
    summary: 'Pre-aggregated Spark SQL tables covering $2.65M revenue across 9,176 orders, monthly MoM growth, hourly intensity, devices, regions, payments, referrers, and CLV.',
    href: '/dashboard/analytics',
  },
  {
    title: 'Kafka Real-Time Streaming',
    question: 'What is trending in the storefront right now?',
    icon: Radio,
    accent: 'text-[#FFC700]',
    cardAccent: 'amber',
    bg: 'bg-amber-400/15 border-amber-500/25',
    summary: '8 Kafka topics processed via Spark Structured Streaming micro-batch windows into Redis pub/sub and FastAPI SSE event streams.',
    href: '/dashboard/realtime',
  },
]

const FIVE_VS: Array<{
  v: string
  metric: string
  detail: string
  accent: CardAccent
  color: string
}> = [
  { v: 'Volume',   metric: '150K → 10M', detail: '150K local snapshot events + 9.47M daily demand CSV rows', accent: 'cyan',    color: '#009EF7' },
  { v: 'Velocity', metric: '8 Kafka Topics', detail: '10s Spark Structured Streaming micro-batches & SSE',    accent: 'amber',   color: '#FFC700' },
  { v: 'Variety',  metric: '8 Event Types', detail: 'CSV, JSON, Snappy Parquet, SQLite/PostgreSQL & Redis',   accent: 'violet',  color: '#7239EA' },
  { v: 'Veracity', metric: '100.0% Valid', detail: 'Spark deduplication, FK & timestamp validation across 4 entities', accent: 'emerald', color: '#50CD89' },
  { v: 'Value',    metric: '$2.65M Rev',   detail: 'ALS Top-K recs, K=6 cohorts, 5-stage funnel & CLV tiers', accent: 'rose',    color: '#F472B6' },
]

const STACK: Array<{ name: string; role: string; ver: string; accent: CardAccent; color: string }> = [
  { name: 'Apache Kafka',   role: 'Event Streaming Broker', ver: '7.5',         accent: 'amber',   color: '#FFC700' },
  { name: 'Hadoop HDFS',    role: 'Partitioned Parquet Lake', ver: '3.3.6',     accent: 'cyan',    color: '#009EF7' },
  { name: 'Apache Spark',   role: 'ETL, SQL & MLlib Engine', ver: '3.5.0',      accent: 'violet',  color: '#7239EA' },
  { name: 'PostgreSQL',     role: 'Serving Layer & Metrics', ver: '16 / SQLite',accent: 'indigo',  color: '#7239EA' },
  { name: 'Redis',          role: 'Cache-Aside & Pub/Sub', ver: '7.2',          accent: 'rose',    color: '#F472B6' },
  { name: 'FastAPI',        role: 'Async REST, SSE & WS', ver: '0.109',         accent: 'emerald', color: '#50CD89' },
  { name: 'Next.js 14',     role: 'Interactive UI & Charts', ver: '14.1',       accent: 'teal',    color: '#50CD89' },
]

export default function LandingPage() {
  const router = useRouter()
  const { enterPresentationMode } = usePresentationStore()
  const { startTour } = useTourStore()

  const handleExploreDashboard = () => {
    enterPresentationMode()
    router.push('/dashboard')
  }

  const handleStartTour = () => {
    enterPresentationMode()
    startTour(0)
    router.push('/dashboard')
  }

  return (
    <div className="min-h-screen flex flex-col">
      <PublicNavbar />

      <main id="main-content" className="flex-1">
        {/* Hero Section */}
        <section className="relative overflow-hidden border-b border-[#2B2B40] bg-grid-pattern">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 lg:py-16">
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.45 }}
                className="lg:col-span-6 space-y-6"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="cyan">Commerce Pulse Atlas · Prism Aurora</Badge>
                  <Badge variant="violet">Apache Spark 3.5 · Kafka · HDFS</Badge>
                  <Badge variant="emerald">ALS + K-Means + Spark SQL</Badge>
                </div>

                <h1 className="text-3xl sm:text-4xl lg:text-5xl font-bold text-white tracking-tight leading-[1.14]">
                  E-Commerce Intelligence,{' '}
                  <span className="text-prism">
                    Engineered with Big Data
                  </span>
                </h1>

                <p className="text-base text-[#A1A5B7] leading-relaxed max-w-2xl">
                  Traditional relational databases bottleneck on millions of clickstream events.{' '}
                  <strong className="text-white font-semibold">BigData Commerce</strong> unifies Apache Kafka, Hadoop HDFS, Spark SQL, Spark MLlib, PostgreSQL, Redis, FastAPI, and Next.js to turn raw shopping interactions into Top-K product recommendations, behavioral customer segments, and conversion analytics.
                </p>

                <div className="flex flex-wrap items-center gap-3 pt-1">
                  <Button variant="primary" size="lg" onClick={handleExploreDashboard}>
                    <LayoutDashboard size={16} aria-hidden="true" />
                    Explore Dashboard
                  </Button>
                  <Link href="/architecture">
                    <Button variant="secondary" size="lg">
                      <Layers size={16} aria-hidden="true" />
                      See How It Works
                    </Button>
                  </Link>
                  <Link href="/research">
                    <Button variant="secondary" size="lg">
                      <FlaskConical size={16} aria-hidden="true" />
                      Research &amp; Data Lab
                    </Button>
                  </Link>
                </div>

                {/* Clear Track Attribution Micro-Strip */}
                <div className="grid grid-cols-3 gap-3 pt-2">
                  <Card accent="cyan" className="p-3.5">
                    <p className="text-xs font-mono text-[#009EF7] font-semibold">Serving Engine</p>
                    <p className="text-lg font-bold text-white tabular mt-0.5">
                      {SNAPSHOT.meta.counts.events.toLocaleString()}
                    </p>
                    <p className="text-xs text-[#7E8299]">Events in ecommerce.db</p>
                  </Card>
                  <Card accent="violet" className="p-3.5">
                    <p className="text-xs font-mono text-[#A855F7] font-semibold">Notebook Study</p>
                    <p className="text-lg font-bold text-white tabular mt-0.5">0.9163</p>
                    <p className="text-xs text-[#7E8299]">LR ROC-AUC · 12,205 sessions</p>
                  </Card>
                  <Card accent="emerald" className="p-3.5">
                    <p className="text-xs font-mono text-[#50CD89] font-semibold">CSV Export Track</p>
                    <p className="text-lg font-bold text-white tabular mt-0.5">9.47M</p>
                    <p className="text-xs text-[#7E8299]">Daily Product Demand Rows</p>
                  </Card>
                </div>
              </motion.div>

              <motion.div
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: 0.1 }}
                className="lg:col-span-6"
              >
                <HeroDataFlowGraphic />
              </motion.div>
            </div>
          </div>
        </section>

        {/* Zone 01: Core Capabilities */}
        <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-6">
          <ZoneBanner
            number="01"
            badge="Platform Modules"
            title="Four Analytical Engines, One Cohesive Interface"
            subtitle="Each module is color-coded by domain and backed by real SQLite/PostgreSQL and PySpark outputs"
            accent="violet"
            rightSlot={
              <Link
                href="/research"
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#009EF7] hover:text-[#009EF7]"
              >
                <FlaskConical size={14} aria-hidden="true" />
                Inspect Research &amp; CSV Datasets <ArrowRight size={13} aria-hidden="true" />
              </Link>
            }
          />

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {PILLARS.map((item, idx) => {
              const Icon = item.icon
              return (
                <motion.div
                  key={item.title}
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.35, delay: idx * 0.06 }}
                >
                  <Card hover accent={item.cardAccent} className="p-5 h-full flex flex-col justify-between space-y-4">
                    <div className="space-y-3">
                      <div className={`w-10 h-10 rounded-xl border flex items-center justify-center ${item.bg}`}>
                        <Icon size={18} className={item.accent} aria-hidden="true" />
                      </div>
                      <p className={`text-xs font-mono font-semibold leading-snug ${item.accent}`}>{item.question}</p>
                      <h3 className="text-base font-semibold text-white">{item.title}</h3>
                      <p className="text-xs text-[#A1A5B7] leading-relaxed">{item.summary}</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        enterPresentationMode()
                        router.push(item.href)
                      }}
                      className={`inline-flex items-center gap-1.5 text-xs font-semibold hover:underline self-start ${item.accent}`}
                    >
                      Open Module <ArrowRight size={12} aria-hidden="true" />
                    </button>
                  </Card>
                </motion.div>
              )
            })}
          </div>
        </section>

        {/* Zone 02: Big Data 5Vs Multi-Color Showcase */}
        <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-12 space-y-6">
          <ZoneBanner
            number="02"
            badge="Big Data 5Vs"
            title="Volume, Velocity, Variety, Veracity & Value"
            subtitle="Concrete project metrics demonstrating all five dimensions of Big Data engineering"
            accent="cyan"
            rightSlot={
              <Link href="/architecture">
                <Button variant="outline" size="sm">
                  Full 5Vs &amp; Pipeline Walkthrough <ArrowRight size={13} aria-hidden="true" />
                </Button>
              </Link>
            }
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
            {FIVE_VS.map((item) => (
              <Card key={item.v} hover accent={item.accent} className="p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono font-bold uppercase tracking-wider" style={{ color: item.color }}>
                    {item.v}
                  </span>
                  <span className="w-2 h-2 rounded-full" style={{ background: item.color }} aria-hidden="true" />
                </div>
                <p className="text-lg font-bold font-mono text-white">{item.metric}</p>
                <p className="text-xs text-[#7E8299] leading-snug">{item.detail}</p>
              </Card>
            ))}
          </div>
        </section>

        {/* Zone 03: Technology Stack & Pipeline Strip */}
        <section className="border-t border-[#2B2B40] bg-[#1B1B29]/70 py-12">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-6">
            <ZoneBanner
              number="03"
              badge="7-Layer Stack"
              title="End-to-End Distributed Architecture"
              subtitle="Events → Kafka & Batch → HDFS → Spark ETL & MLlib → PostgreSQL & Redis → FastAPI → Next.js"
              accent="emerald"
            />

            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
              {STACK.map((s) => (
                <Card key={s.name} hover accent={s.accent} className="p-3.5 text-center space-y-1">
                  <p className="text-xs font-bold text-white">{s.name}</p>
                  <p className="text-xs font-mono font-semibold" style={{ color: s.color }}>v{s.ver}</p>
                  <p className="text-xs text-[#7E8299] leading-tight">{s.role}</p>
                </Card>
              ))}
            </div>

            {/* Unified Telemetry Callout */}
            <Card variant="glass" elevated accent="prism" className="p-5 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
              <div className="flex items-start gap-3">
                <ShieldCheck size={20} className="text-[#50CD89] mt-0.5 flex-shrink-0" aria-hidden="true" />
                <div className="space-y-1">
                  <h3 className="text-sm font-semibold text-white">
                    Unified Live Telemetry, SQLite Serving &amp; Multi-Track Evaluation
                  </h3>
                  <p className="text-xs text-[#A1A5B7] max-w-2xl leading-relaxed">
                    All 12 dashboard modules query the live FastAPI engine (<code className="font-mono text-[#009EF7]">http://localhost:8000/api/v1</code>) directly across 150,000 events, 15,001 users, and 3,000 products — while keeping notebook ML studies and 10M-row CSV exports strictly isolated in Research &amp; Data Lab.
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2.5 flex-shrink-0">
                <Button variant="primary" size="sm" onClick={handleExploreDashboard}>
                  <Database size={13} aria-hidden="true" />
                  Launch Dashboard
                </Button>
                <Link href="/research">
                  <Button variant="outline" size="sm">
                    <FlaskConical size={13} aria-hidden="true" />
                    Research Lab
                  </Button>
                </Link>
              </div>
            </Card>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#2B2B40] py-6 px-4 sm:px-6 lg:px-8 text-xs text-[#7E8299] bg-[#1B1B29]">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3">
          <p>
            <strong className="text-white">BigData Commerce · Commerce Pulse Atlas</strong> · Real-Time E-Commerce Intelligence &amp; ML Recommendation Platform
          </p>
          <p className="font-mono text-xs text-[#009EF7]">Apache Spark · Kafka · HDFS · FastAPI · Next.js 14</p>
        </div>
      </footer>
    </div>
  )
}
