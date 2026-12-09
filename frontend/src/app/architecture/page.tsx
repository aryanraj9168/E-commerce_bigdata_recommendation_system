'use client'
import { PublicNavbar } from '@/components/layout/PublicNavbar'
import { InteractiveArchitecture } from '@/components/architecture/InteractiveArchitecture'
import { Badge, Button } from '@/components/ui/index'
import { useRouter } from 'next/navigation'
import { usePresentationStore } from '@/store/presentation'
import { LayoutDashboard, FlaskConical } from 'lucide-react'
import Link from 'next/link'

export default function ArchitecturePage() {
  const router = useRouter()
  const { enterPresentationMode } = usePresentationStore()

  return (
    <div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <main id="main-content" className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
        <div className="flex flex-wrap items-end justify-between gap-4 pb-6 border-b border-[#2B2B40]">
          <div className="space-y-2 max-w-3xl">
            <Badge variant="orange">System Design & Big Data 5Vs</Badge>
            <h1 className="text-3xl font-bold text-white tracking-tight">
              Architecture & Pipeline Mechanics
            </h1>
            <p className="text-sm text-[#92929F] leading-relaxed">
              Explore every stage of the BigData Commerce stack — from real Kaggle e-commerce events and Kafka topics to Hadoop HDFS Parquet storage, PySpark MLlib training, and sub-millisecond FastAPI serving.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link href="/research">
              <Button variant="outline" size="sm">
                <FlaskConical size={14} aria-hidden="true" />
                Research & Data Lab
              </Button>
            </Link>
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                enterPresentationMode()
                router.push('/dashboard')
              }}
            >
              <LayoutDashboard size={14} aria-hidden="true" />
              Open Dashboard
            </Button>
          </div>
        </div>

        <InteractiveArchitecture />
      </main>
    </div>
  )
}
