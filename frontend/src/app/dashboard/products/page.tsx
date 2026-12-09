'use client'
import { useState } from 'react'
import { productsApi } from '@/lib/api'
import { SNAPSHOT, getSnapshotProducts } from '@/data/snapshotClient'
import { useLiveOrSnapshot } from '@/lib/useLiveOrSnapshot'
import { formatCurrency, formatNumber } from '@/lib/utils'
import { Card, Badge, Skeleton, EmptyState, Button, ApiOfflinePanel, Takeaway } from '@/components/ui/index'
import { PresentationBanner } from '@/components/ui/PresentationBanner'
import { Topbar } from '@/components/layout/Topbar'
import { Search, Star, Package } from 'lucide-react'

export default function ProductsPage() {
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')
  const [sort, setSort] = useState('rating_avg')

  const productsQ = useLiveOrSnapshot({
    queryKey: ['products', page, search, category, sort],
    queryFn: () =>
      productsApi.list({ page, size: 24, search, category, sort_by: sort, order: 'desc' }).then((r) => r.data),
    snapshotData: getSnapshotProducts({ page, size: 24, search, category, sort_by: sort, order: 'desc' }),
  })

  const catsQ = useLiveOrSnapshot({
    queryKey: ['products', 'categories'],
    queryFn: () => productsApi.categories().then((r) => r.data),
    snapshotData: { categories: SNAPSHOT.productCategories },
  })

  const products = productsQ.data?.items || []
  const total = productsQ.data?.total || 0
  const pages = productsQ.data?.pages || 1

  return (
    <div>
      <Topbar title="Products" subtitle="Product catalog metadata · category filtering · rating & pricing" />
      <div className="p-4 sm:p-6 space-y-4">
        <Takeaway tone="info">
          <strong>Main takeaway:</strong> Browse and filter the <strong>3,000-product catalog</strong> across <strong>12 categories</strong> by keyword, category, rating, price, review volume, or discount percentage.
        </Takeaway>

        <PresentationBanner
          usingSnapshot={productsQ.usingSnapshot}
          apiOffline={productsQ.apiOffline}
          onRetry={() => productsQ.refetch()}
        />

        {productsQ.isError && (
          <ApiOfflinePanel
            onRetry={() => productsQ.refetch()}
            requiredServices={['FastAPI (:8000)', 'PostgreSQL / SQLite']}
          />
        )}

        {/* Filters */}
        <Card className="p-4">
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-2 flex-1 min-w-[200px] px-3 py-2 rounded-xl bg-[#1B1B29] border border-[#2B2B40]">
              <Search size={13} className="text-[#7E8299] flex-shrink-0" aria-hidden="true" />
              <label htmlFor="product-search" className="visually-hidden">Search products</label>
              <input
                id="product-search"
                type="search"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value)
                  setPage(1)
                }}
                className="flex-1 bg-transparent text-xs text-white placeholder-[#7E8299] focus:outline-none"
                placeholder="Search products by name, ID, or brand…"
              />
            </div>

            <label htmlFor="product-category" className="visually-hidden">Filter by category</label>
            <select
              id="product-category"
              value={category}
              onChange={(e) => {
                setCategory(e.target.value)
                setPage(1)
              }}
              className="px-3 py-2 rounded-xl text-xs text-white bg-[#1B1B29] border border-[#2B2B40] focus:outline-none"
            >
              <option value="">All categories</option>
              {(catsQ.data?.categories || []).map((c: string) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>

            <label htmlFor="product-sort" className="visually-hidden">Sort products</label>
            <select
              id="product-sort"
              value={sort}
              onChange={(e) => setSort(e.target.value)}
              className="px-3 py-2 rounded-xl text-xs text-white bg-[#1B1B29] border border-[#2B2B40] focus:outline-none"
            >
              <option value="rating_avg">Sort: Rating</option>
              <option value="price">Sort: Price</option>
              <option value="rating_count">Sort: Reviews</option>
              <option value="discount_pct">Sort: Discount</option>
            </select>

            <span className="text-xs text-[#7E8299] ml-auto tabular">
              {formatNumber(total)} matching{productsQ.usingSnapshot ? ' (indexed catalog)' : ''}
            </span>
          </div>
        </Card>

        {/* Grid */}
        {productsQ.isLoading ? (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6 gap-3">
            {Array.from({ length: 12 }).map((_, i) => (
              <Card key={i} className="p-3.5 space-y-2">
                <Skeleton className="h-3 w-16" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-3 w-20" />
                <Skeleton className="h-4 w-12" />
              </Card>
            ))}
          </div>
        ) : products.length === 0 ? (
          <EmptyState icon={<Package size={32} />} title="No matching products" description="Try clearing search or category filters." />
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6 gap-3">
            {products.map(
              (p: {
                product_id: string
                name: string
                brand?: string
                category: string
                price: number
                discount_pct?: number
                rating_avg?: number
                stock_quantity?: number
              }) => (
                <Card key={p.product_id} hover className="p-3.5 flex flex-col gap-2">
                  <div className="flex items-start justify-between">
                    <span className="text-xs text-[#7E8299] font-mono">{p.product_id}</span>
                    {(p.discount_pct ?? 0) > 0 && (
                      <span className="text-xs font-semibold text-[#50CD89]">-{Math.round(Number(p.discount_pct))}%</span>
                    )}
                  </div>
                  <p className="text-xs font-semibold text-white leading-snug line-clamp-2 flex-1">{p.name}</p>
                  <p className="text-xs text-[#7E8299] truncate">{p.brand || '—'}</p>
                  <Badge variant="cyan" className="self-start text-xs">
                    {p.category}
                  </Badge>
                  <div className="flex items-center justify-between pt-1.5 border-t border-[#2B2B40]">
                    <span className="text-sm font-bold text-white tabular">{formatCurrency(Number(p.price))}</span>
                    {(p.rating_avg ?? 0) > 0 && (
                      <span className="flex items-center gap-0.5 text-xs text-[#FFC700]">
                        <Star size={10} className="fill-amber-300" aria-hidden="true" />
                        {Number(p.rating_avg).toFixed(1)}
                      </span>
                    )}
                  </div>
                  {(p.stock_quantity ?? 99) <= 10 && (p.stock_quantity ?? 0) > 0 && (
                    <span className="text-xs text-[#FFC700]">Only {p.stock_quantity} left</span>
                  )}
                </Card>
              )
            )}
          </div>
        )}

        {pages > 1 && (
          <div className="flex items-center justify-center gap-2">
            <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
              Previous
            </Button>
            <span className="text-xs text-[#92929F] px-2">
              Page {page} of {pages}
            </span>
            <Button variant="outline" size="sm" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>
              Next
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}
