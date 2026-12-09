/**
 * Zustand auth store — persists token in cookies.
 */
import { create } from 'zustand'
import Cookies from 'js-cookie'
import { authApi } from '@/lib/api'

interface AuthState {
  user:       { userId: string; role: string; email?: string } | null
  isLoading:  boolean
  isLoggedIn: boolean
  login:    (email: string, password: string) => Promise<void>
  logout:   () => void
  setUser:  (user: AuthState['user']) => void
}

const getInitialUser = () => {
  if (typeof window === 'undefined') return null
  try {
    const raw = Cookies.get('user_info')
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export const useAuthStore = create<AuthState>((set) => ({
  user:      getInitialUser(),
  isLoading: false,
  isLoggedIn: Boolean(Cookies.get('access_token')),

  login: async (email, password) => {
    set({ isLoading: true })
    try {
      const { data } = await authApi.login(email, password)
      Cookies.set('access_token',  data.access_token,  { expires: 1 })
      Cookies.set('refresh_token', data.refresh_token, { expires: 7 })
      const user = { userId: data.user_id, role: data.role }
      Cookies.set('user_info', JSON.stringify(user), { expires: 1 })
      set({
        isLoggedIn: true,
        isLoading:  false,
        user,
      })
    } catch (err) {
      set({ isLoading: false })
      throw err
    }
  },

  logout: () => {
    Cookies.remove('access_token')
    Cookies.remove('refresh_token')
    Cookies.remove('user_info')
    set({ user: null, isLoggedIn: false })
    if (typeof window !== 'undefined') window.location.href = '/login'
  },

  setUser: (user) => set({ user }),
}))
