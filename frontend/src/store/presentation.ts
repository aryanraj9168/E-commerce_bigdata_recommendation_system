'use client'
import { create } from 'zustand'

interface PresentationState {
  isPresentationMode: boolean
  snapshotFallbackActive: boolean
  enterPresentationMode: () => void
  exitPresentationMode: () => void
  enableSnapshotFallback: () => void
  disableSnapshotFallback: () => void
}

export const usePresentationStore = create<PresentationState>((set) => ({
  isPresentationMode: false,
  snapshotFallbackActive: false,

  enterPresentationMode: () => {
    if (typeof window !== 'undefined') {
      window.sessionStorage.setItem('bdc_presentation_mode', 'true')
    }
    set({ isPresentationMode: true })
  },

  exitPresentationMode: () => {
    if (typeof window !== 'undefined') {
      window.sessionStorage.removeItem('bdc_presentation_mode')
    }
    set({ isPresentationMode: false })
  },

  enableSnapshotFallback: () => set({ snapshotFallbackActive: true }),
  disableSnapshotFallback: () => set({ snapshotFallbackActive: false }),
}))
