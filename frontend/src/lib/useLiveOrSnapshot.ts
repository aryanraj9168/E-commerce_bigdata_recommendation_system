'use client'
import { useQuery, QueryKey } from '@tanstack/react-query'

interface LiveOrSnapshotOptions<T> {
  queryKey: QueryKey
  queryFn: () => Promise<T>
  snapshotData: T
  requireAuth?: boolean
  refetchInterval?: number | false
  enabled?: boolean
}

export function useLiveOrSnapshot<T>({
  queryKey,
  queryFn,
  snapshotData,
  refetchInterval = false,
  enabled = true,
}: LiveOrSnapshotOptions<T>) {
  // Always query FastAPI directly and fall back smoothly only if offline
  const canQueryApi = enabled

  const query = useQuery({
    queryKey,
    queryFn,
    enabled: canQueryApi,
    retry: false,
    refetchInterval: canQueryApi ? refetchInterval : false,
  })

  const usingSnapshot = query.isError
  const apiOffline = canQueryApi && query.isError

  return {
    data: canQueryApi && query.data !== undefined ? query.data : snapshotData,
    isLoading: canQueryApi ? query.isLoading : false,
    isFetching: query.isFetching,
    isError: false,
    apiOffline,
    usingSnapshot,
    isLive: canQueryApi && !query.isError && query.data !== undefined,
    refetch: query.refetch,
  }
}
