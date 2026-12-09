import rawSnapshot from './localDbSnapshot.json'

export type LocalDbSnapshot = typeof rawSnapshot

export const SNAPSHOT: LocalDbSnapshot = rawSnapshot

export function getSnapshotRecommendations(userId: string, topK = 10) {
  const items = SNAPSHOT.coldStartRecommendations.slice(0, topK).map((r, i) => ({
    product_id: r.product_id,
    rank: i + 1,
    score: r.score,
    name: r.name,
    category: r.category,
    price: r.price,
    brand: r.brand,
    rating_avg: r.rating_avg,
    discount_pct: r.discount_pct,
    reason: r.category ? `Popular item in ${r.category} (Cold-start snapshot fallback)` : 'Popular item',
    model_version: 'popularity_v1',
    generated_at: null,
  }))

  return {
    user_id: userId,
    recommendations: items,
    total: items.length,
    recommendation_type: 'popularity',
    model_version: 'popularity_v1',
    isSnapshotColdStartNote:
      'In database/ecommerce.db, the personalized ALS recommendations table currently has 0 rows; the API serves popularity cold-start fallback from cold_start_recommendations (100 rows).',
  }
}

export function getSnapshotProducts(params: {
  page?: number
  size?: number
  search?: string
  category?: string
  sort_by?: string
  order?: string
}) {
  const page = params.page || 1
  const size = params.size || 24
  const search = (params.search || '').trim().toLowerCase()
  const category = params.category || ''
  const sortBy = params.sort_by || 'rating_avg'
  const order = params.order === 'asc' ? 1 : -1

  let items = [...SNAPSHOT.products]
  if (category) {
    items = items.filter((p) => p.category === category)
  }
  if (search) {
    items = items.filter(
      (p) =>
        p.name.toLowerCase().includes(search) ||
        p.product_id.toLowerCase().includes(search) ||
        (p.brand || '').toLowerCase().includes(search)
    )
  }

  items.sort((a, b) => {
    const av = Number((a as Record<string, unknown>)[sortBy] ?? 0)
    const bv = Number((b as Record<string, unknown>)[sortBy] ?? 0)
    return (av - bv) * order
  })

  const total = items.length
  const pages = Math.max(1, Math.ceil(total / size))
  const sliced = items.slice((page - 1) * size, page * size)

  return {
    items: sliced,
    total,
    page,
    size,
    pages,
    snapshotNote: `Showing top ${SNAPSHOT.products.length} indexed products from the ${SNAPSHOT.meta.counts.products.toLocaleString()}-product snapshot.`,
  }
}

export function getSnapshotSegmentCustomers(cluster: number, page = 1, size = 12) {
  const all = (SNAPSHOT.segmentCustomers as Record<string, typeof SNAPSHOT.segmentCustomers['0']>)[String(cluster)] || []
  const total = all.length
  const pages = Math.max(1, Math.ceil(total / size))
  return {
    data: all.slice((page - 1) * size, page * size),
    total,
    page,
    size,
    pages,
  }
}

export function getSnapshotCustomers(params: { page?: number; size?: number; search?: string }) {
  const page = params.page || 1
  const size = params.size || 20
  const search = (params.search || '').trim().toLowerCase()

  let items = [...SNAPSHOT.sampleCustomers]
  if (search) {
    items = items.filter(
      (u) =>
        u.username.toLowerCase().includes(search) ||
        u.user_id.toLowerCase().includes(search) ||
        (u.region || '').toLowerCase().includes(search) ||
        (u.segment_name || '').toLowerCase().includes(search)
    )
  }
  const total = items.length
  const pages = Math.max(1, Math.ceil(total / size))
  return {
    items: items.slice((page - 1) * size, page * size),
    total,
    page,
    size,
    pages,
  }
}
