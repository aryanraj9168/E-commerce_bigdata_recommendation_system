'use client'
import { useState } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { useAuthStore } from '@/store/auth'
import { usePresentationStore } from '@/store/presentation'
import { BrandMark } from '@/components/brand/BrandMark'
import { Card, Badge, Button, ErrorState } from '@/components/ui/index'
import { Lock, Mail, Eye, ArrowRight, ShieldCheck } from 'lucide-react'

export default function LoginPage() {
  const router = useRouter()
  const { login, isLoading, isLoggedIn, user, logout } = useAuthStore()
  const { enterPresentationMode } = usePresentationStore()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!email.trim() || !password) {
      setError('Please enter both your email and password.')
      return
    }
    try {
      await login(email.trim(), password)
      router.push('/dashboard')
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Authentication failed. Verify your credentials and ensure FastAPI (:8000) is running.'
      setError(msg)
    }
  }

  const handleReadOnlyPresentation = () => {
    enterPresentationMode()
    router.push('/dashboard')
  }

  return (
    <main id="main-content" className="min-h-screen flex items-center justify-center p-4">
      <div className="max-w-md w-full space-y-5">
        <div className="text-center space-y-2">
          <Link href="/" className="inline-flex items-center gap-3 justify-center">
            <BrandMark size={38} />
            <div className="text-left">
              <span className="block text-base font-bold text-white tracking-tight">
                BigData Commerce
              </span>
              <span className="block text-xs font-mono uppercase tracking-widest text-[#009EF7]">
                Commerce Pulse Atlas
              </span>
            </div>
          </Link>
        </div>

        <Card variant="glass" elevated className="edge-glow p-6 space-y-5">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <Badge variant="cyan">JWT Role Authentication</Badge>
              {isLoggedIn && user && (
                <Badge variant="emerald">Signed in ({user.role})</Badge>
              )}
            </div>
            <h1 className="text-xl font-bold text-white">Sign in to Authenticated Session</h1>
            <p className="text-xs text-[#92929F] leading-relaxed">
              Authenticate against <code className="font-mono text-white">POST /api/v1/auth/login</code> for role-scoped endpoints (<code className="font-mono">/api/v1/users/me</code>), or continue in Read-Only Presentation Mode.
            </p>
          </div>

          {error && <ErrorState title="Sign-in error" description={error} />}

          {isLoggedIn && user ? (
            <div className="rounded-xl p-4 bg-emerald-400/10 border border-emerald-500/25 space-y-3">
              <div className="flex items-center gap-2 text-xs text-[#50CD89]">
                <ShieldCheck size={15} className="text-[#50CD89]" aria-hidden="true" />
                <span>
                  Authenticated as <strong className="font-mono">{user.userId}</strong> (role:{' '}
                  <strong className="font-mono">{user.role}</strong>)
                </span>
              </div>
              <div className="flex items-center gap-2">
                <Button variant="primary" size="sm" onClick={() => router.push('/dashboard')}>
                  Continue to Dashboard
                  <ArrowRight size={13} aria-hidden="true" />
                </Button>
                <Button variant="secondary" size="sm" onClick={logout}>
                  Sign Out
                </Button>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-1.5">
                <label htmlFor="login-email" className="block text-xs font-medium text-[#92929F]">
                  Email address
                </label>
                <div className="flex items-center gap-2.5 px-3.5 py-2.5 rounded-xl bg-[#1B1B29] border border-[#2B2B40] focus-within:border-sky-500/25">
                  <Mail size={14} className="text-[#7E8299] flex-shrink-0" aria-hidden="true" />
                  <input
                    id="login-email"
                    type="email"
                    autoComplete="username"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="user@example.com"
                    className="w-full bg-transparent text-xs text-white focus:outline-none"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="login-password" className="block text-xs font-medium text-[#92929F]">
                  Password
                </label>
                <div className="flex items-center gap-2.5 px-3.5 py-2.5 rounded-xl bg-[#1B1B29] border border-[#2B2B40] focus-within:border-sky-500/25">
                  <Lock size={14} className="text-[#7E8299] flex-shrink-0" aria-hidden="true" />
                  <input
                    id="login-password"
                    type="password"
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter account password"
                    className="w-full bg-transparent text-xs text-white focus:outline-none"
                  />
                </div>
              </div>

              <Button type="submit" variant="primary" size="md" className="w-full" disabled={isLoading}>
                {isLoading ? 'Signing in…' : 'Sign In with JWT'}
                <ArrowRight size={14} aria-hidden="true" />
              </Button>
            </form>
          )}

          <div className="pt-4 border-t border-[#2B2B40] space-y-2.5">
            <p className="text-xs text-[#7E8299] text-center">
              Evaluating the project? Explore the verified read-only snapshot and analytics without signing in:
            </p>
            <Button
              type="button"
              variant="outline"
              size="md"
              className="w-full"
              onClick={handleReadOnlyPresentation}
            >
              <Eye size={14} aria-hidden="true" />
              Explore in Read-Only Presentation Mode
            </Button>
          </div>
        </Card>
      </div>
    </main>
  )
}
