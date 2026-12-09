'use client'
import { create } from 'zustand'

export interface TourStop {
  id: string
  step: number
  title: string
  route: string
  targetSelector?: string
  badge: string
  summary: string
  takeaway: string
  moduleRef: string
}

export const TOUR_STOPS: TourStop[] = [
  {
    id: 'overview',
    step: 1,
    title: 'Overview Metrics & Commerce Pulse Atlas',
    route: '/dashboard',
    targetSelector: '#tour-overview-anchor',
    badge: 'Stop 1 of 5 · Executive Pulse',
    summary:
      'Start here to see how 150,000 customer interactions across 15,000 generated profiles translate into $2.65M revenue and 9,176 completed orders. Use the interactive Commerce Pulse Atlas below to inspect every stage from clickstream events to ML outputs.',
    takeaway:
      '88.91% of checkout-intent sessions complete a purchase ($289.24 AOV), with Electronics (39.6%) and Jewelry & Watches (31.5%) driving over 71% of revenue.',
    moduleRef: 'bigdata/analytics/sales_analytics_job.py → GET /api/v1/analytics/overview',
  },
  {
    id: 'recommendations',
    step: 2,
    title: 'ALS Personalized Recommendations',
    route: '/dashboard/recommendations',
    targetSelector: '#tour-recommendations-anchor',
    badge: 'Stop 2 of 5 · Collaborative Filtering',
    summary:
      'Look up any shopper (e.g., U0000001) and choose Top 5, 10, or 20 items. Spark MLlib Alternating Least Squares converts 8 weighted implicit signals (view 1.0 → purchase 5.0) into user/item latent factors, while new or unseen users automatically receive Cold-Start Popularity rankings.',
    takeaway:
      'Tuned ALS (rank=10, reg=0.1, alpha=40) achieves NDCG@10 = 0.6788 and MAP@10 = 0.5826 on the v1.2.0 snapshot, with zero-latency fallback for cold-start users.',
    moduleRef: 'bigdata/ml/recommendation_job.py → GET /api/v1/recommendations/{user_id}',
  },
  {
    id: 'segments',
    step: 3,
    title: 'K-Means Customer Segments',
    route: '/dashboard/segments',
    targetSelector: '#tour-segments-anchor',
    badge: 'Stop 3 of 5 · Behavioral Clustering',
    summary:
      'Explore how 8,000 active customers are standardized with StandardScaler across 10 RFM & engagement dimensions (spend, frequency, AOV, recency, category diversity, sessions, views, carts, rating, return rate) and grouped by K-Means.',
    takeaway:
      'K=6 behavioral clusters (Silhouette = 0.4386, WSSSE = 21,622.6) separate Discount & Bargain Hunters (92.99%) from High-Value Champions & Power Buyers.',
    moduleRef: 'bigdata/ml/segmentation_job.py → GET /api/v1/customers/segments',
  },
  {
    id: 'quality',
    step: 4,
    title: 'Data Quality & Veracity Checks',
    route: '/dashboard/quality',
    targetSelector: '#tour-quality-anchor',
    badge: 'Stop 4 of 5 · Data Veracity',
    summary:
      'Inspect raw, valid, rejected, duplicate, and null-imputed counts across all 4 core entities: events (150,000), users (15,000), transactions (10,464), and products (3,000). Compare the intended dirty-data cleaning pipeline against the verified post-cleaned snapshot.',
    takeaway:
      'All 178,464 stored records across 4 entities pass schema, price, timestamp, and deduplication checks with a 100.0% post-cleaning quality score.',
    moduleRef: 'bigdata/spark/cleaning_job.py → GET /api/v1/analytics/quality',
  },
  {
    id: 'pipeline',
    step: 5,
    title: 'End-to-End Spark & HDFS Pipeline',
    route: '/dashboard/pipeline',
    targetSelector: '#tour-pipeline-anchor',
    badge: 'Stop 5 of 5 · Data Engineering',
    summary:
      'Follow the 7 ordered batch jobs—ingestion, cleaning, feature engineering, sales analytics, ALS recommendations, model evaluation, and K-Means segmentation—with exact record counts, execution durations, and timestamps.',
    takeaway:
      'All 7 pipeline stages completed in 125.1s total across 150,000 events, writing curated tables to PostgreSQL/SQLite and hot keys to Redis.',
    moduleRef: 'scripts/run_full_pipeline.py → GET /api/v1/system/pipeline-status',
  },
]

interface TourState {
  isActive: boolean
  isPaused: boolean
  currentIndex: number
  startTour: (index?: number) => void
  pauseTour: () => void
  resumeTour: () => void
  nextStop: () => void
  prevStop: () => void
  goToStop: (index: number) => void
  exitTour: () => void
}

export const useTourStore = create<TourState>((set, get) => ({
  isActive: false,
  isPaused: false,
  currentIndex: 0,
  startTour: (index = 0) => set({ isActive: true, isPaused: false, currentIndex: index }),
  pauseTour: () => set({ isPaused: true }),
  resumeTour: () => set({ isPaused: false }),
  nextStop: () => {
    const next = get().currentIndex + 1
    if (next >= TOUR_STOPS.length) {
      set({ isActive: false, isPaused: false, currentIndex: 0 })
    } else {
      set({ currentIndex: next, isPaused: false })
    }
  },
  prevStop: () => {
    const prev = Math.max(0, get().currentIndex - 1)
    set({ currentIndex: prev, isPaused: false })
  },
  goToStop: (index: number) => {
    if (index >= 0 && index < TOUR_STOPS.length) {
      set({ isActive: true, isPaused: false, currentIndex: index })
    }
  },
  exitTour: () => set({ isActive: false, isPaused: false }),
}))
