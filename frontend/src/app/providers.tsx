'use client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useState } from 'react'
import { Toaster } from 'react-hot-toast'
import { MotionConfig } from 'framer-motion'

export function Providers({ children }: { children: React.ReactNode }) {
  const [qc] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 30_000,
            retry: 1,
            refetchOnWindowFocus: false,
          },
        },
      })
  )

  return (
    <MotionConfig reducedMotion="user">
      <QueryClientProvider client={qc}>
        {children}
        <Toaster
          position="bottom-right"
          toastOptions={{
            duration: 4000,
            style: {
              background: '#1E1E2D',
              color: '#FFFFFF',
              border: '1px solid #2B2B40',
              borderRadius: '12px',
              fontSize: '13px',
              boxShadow: '0 8px 24px -8px rgba(234, 240, 255,0.12)',
              fontFamily: 'ui-sans-serif, system-ui, sans-serif',
            },
          }}
        />
      </QueryClientProvider>
    </MotionConfig>
  )
}
