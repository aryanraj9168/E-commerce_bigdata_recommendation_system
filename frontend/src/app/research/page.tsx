'use client'
import { PublicNavbar } from '@/components/layout/PublicNavbar'
import { ResearchDataLab } from '@/components/research/ResearchDataLab'
import { Badge, Button } from '@/components/ui/index'
import Link from 'next/link'
import { Layers } from 'lucide-react'

export default function PublicResearchPage() {
  return (
    <div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <main id="main-content" className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4 pb-6 border-b border-[#2B2B40]">
          <div className="space-y-2 max-w-3xl">
            <Badge variant="violet">Research & Data Lab</Badge>
            <h1 className="text-3xl font-bold text-white tracking-tight">
              Experimental Tracks, Reports & CSV Exports
            </h1>
            <p className="text-sm text-[#92929F] leading-relaxed">
              Inspect verified SQLite platform datasets, Kaggle PySpark notebook results, report benchmarks, and server-paginated 10M-transaction CSV exports without blending incompatible datasets.
            </p>
          </div>
          <Link href="/architecture">
            <Button variant="outline" size="sm">
              <Layers size={14} aria-hidden="true" />
              Architecture & 5Vs
            </Button>
          </Link>
        </div>

        <ResearchDataLab />
      </main>
    </div>
  )
}
