import type { Metadata } from 'next'
import './globals.css'
import { Providers } from './providers'
import { GuidedTour } from '@/components/tour/GuidedTour'

export const metadata: Metadata = {
  title: 'BigData Commerce — Storefront Merchandising, Recommendations & Big Data Intelligence',
  description:
    'E-commerce storefront analytics, product catalog intelligence, ALS personalized recommendations, and K-Means shopper segmentation powered by Apache Spark, Kafka, HDFS, PostgreSQL, Redis, FastAPI, and Next.js.',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased selection:bg-emerald-600/15 selection:text-emerald-950">
        <div className="aurora-bg" aria-hidden="true">
          <div className="aurora-grid" />
        </div>
        <a href="#main-content" className="skip-link visually-hidden">
          Skip to main content
        </a>
        <div className="relative z-10 min-h-screen flex flex-col">
          <Providers>
            {children}
            <GuidedTour />
          </Providers>
        </div>
      </body>
    </html>
  )
}
