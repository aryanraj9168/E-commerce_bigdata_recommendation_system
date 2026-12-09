'use client'
import { createContext, useContext } from 'react'

export const DashboardShellContext = createContext<{
  openMobileMenu?: () => void
  mobileOpen: boolean
}>({ mobileOpen: false })

export function useDashboardShell() {
  return useContext(DashboardShellContext)
}
