/**
 * Axios API client with interceptors for auth and error handling.
 */
import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios'
import Cookies from 'js-cookie'

// Use configured external FastAPI URL if set; otherwise use same-origin Next.js /api/v1 Vercel Functions
const BASE_URL = process.env.NEXT_PUBLIC_API_URL || ''
export const API_BASE_URL = BASE_URL
export const API_PREFIX = '/api/v1'

export const api = axios.create({
  baseURL: `${BASE_URL}${API_PREFIX}`,
  timeout: 15_000,
  headers: { 'Content-Type': 'application/json' },
})

// Request: attach Bearer token when authenticated
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = Cookies.get('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Response: clear stale cookies cleanly without hijacking navigation
api.interceptors.response.use(
  (res) => res,
  async (error: AxiosError) => {
    if (error.response?.status === 401) {
      Cookies.remove('access_token')
      Cookies.remove('refresh_token')
      Cookies.remove('user_info')
    }
    return Promise.reject(error)
  }
)

// ─── API functions ───────────────────────────────────────────────────────────

export const authApi = {
  login:    (email: string, password: string) => api.post('/auth/login',   { email, password }),
  register: (data: Record<string, unknown>)   => api.post('/auth/register', data),
  refresh:  (token: string)                   => api.post('/auth/refresh', { refresh_token: token }),
}

export const analyticsApi = {
  overview:         ()             => api.get('/analytics/overview'),
  dailyRevenue:     (days = 90)    => api.get(`/analytics/revenue/daily?days=${days}`),
  monthlyRevenue:   ()             => api.get('/analytics/revenue/monthly'),
  hourlyRevenue:    ()             => api.get('/analytics/revenue/hourly'),
  categories:       ()             => api.get('/analytics/categories'),
  topProducts:      (limit = 20, category?: string) =>
    api.get(`/analytics/products/top?limit=${limit}${category ? `&category=${encodeURIComponent(category)}` : ''}`),
  trendingProducts: (limit = 20)   => api.get(`/analytics/products/trending?limit=${limit}`),
  funnel:           ()             => api.get('/analytics/funnel'),
  devices:          ()             => api.get('/analytics/devices'),
  regions:          ()             => api.get('/analytics/regions'),
  clv:              ()             => api.get('/analytics/clv'),
  payments:         ()             => api.get('/analytics/payments'),
  referrers:        ()             => api.get('/analytics/referrers'),
  discountImpact:   ()             => api.get('/analytics/discount-impact'),
  quality:          ()             => api.get('/analytics/quality'),
}

export const recommendationsApi = {
  get:        (userId: string, topK = 10) => api.get(`/recommendations/${encodeURIComponent(userId)}?top_k=${topK}`),
  getSimilar: (userId: string, topK = 10) => api.get(`/recommendations/${encodeURIComponent(userId)}/similar?top_k=${topK}`),
}

export const segmentsApi = {
  summary:      ()                                   => api.get('/customers/segments'),
  distribution: ()                                   => api.get('/customers/segments/distribution'),
  customers:    (cluster: number, page = 1, size = 20) =>
    api.get(`/customers/segments/customers?cluster=${cluster}&page=${page}&size=${size}`),
  directory:    (params: { page?: number; size?: number; search?: string }) =>
    api.get('/customers/segments/directory', { params }),
}

export const productsApi = {
  list:       (params: Record<string, unknown>) => api.get('/products', { params }),
  get:        (id: string)                      => api.get(`/products/${encodeURIComponent(id)}`),
  categories: ()                                => api.get('/products/categories/list'),
}

export const usersApi = {
  me:   ()                             => api.get('/users/me'),
  get:  (id: string)                   => api.get(`/users/${encodeURIComponent(id)}`),
  list: (params: Record<string, unknown>) => api.get('/users', { params }),
}

export const streamingApi = {
  status:          ()           => api.get('/streaming/status'),
  trending:        (limit = 20) => api.get(`/streaming/trending?limit=${limit}`),
  recentPurchases: (limit = 20) => api.get(`/streaming/recent-purchases?limit=${limit}`),
  eventFeed:       (limit = 50) => api.get(`/streaming/event-feed?limit=${limit}`),
}

export const systemApi = {
  health:         () => api.get('/system/health'),
  pipelineStatus: () => api.get('/system/pipeline-status'),
  models:         () => api.get('/system/models'),
}
