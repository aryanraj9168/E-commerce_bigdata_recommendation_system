'use client'
import { Topbar } from '@/components/layout/Topbar'
import { ResearchDataLab } from '@/components/research/ResearchDataLab'

export default function DashboardResearchPage() {
  return (
    <div>
      <Topbar
        title="Research & Data Lab"
        subtitle="Isolated experimental tracks · Snapshot DB, Kaggle Notebook, Report Tables & 10M CSV Exports"
      />
      <div className="p-4 sm:p-6">
        <ResearchDataLab />
      </div>
    </div>
  )
}
