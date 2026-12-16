"use client"

import { useEffect, useState } from "react"
import { useQuery } from "@tanstack/react-query"
import { sessionFetch } from "@/components/session-cache"
import { clampPage, DEFAULT_PAGE_SIZE, validatePage, type PageSize } from "@/lib/pagination"
import { CatalogPager } from "./catalog-pager"
import { Input } from "./input"
import { NativeSelect } from "./native-select"

export function usePagedCollection<T>({ path, queryKey, page, setPage, sort = "created_at", direction = "desc", filters = {}, enabled = true }: {
  path: string; queryKey: readonly unknown[]; page: number; setPage: (page: number) => void
  sort?: string; direction?: string; filters?: Record<string, string>; enabled?: boolean
}) {
  const [pageSize, setSize] = useState<PageSize>(DEFAULT_PAGE_SIZE)
  const [search, setSearch] = useState("")
  const [term, setTerm] = useState("")
  const [sortBy, setSort] = useState(sort)
  const [sortOrder, setDirection] = useState(direction)
  useEffect(() => {
    if (search.trim() === term) return
    const timer = setTimeout(() => { setTerm(search.trim()); setPage(0) }, 250)
    return () => clearTimeout(timer)
  }, [search, term, setPage])
  const params = new URLSearchParams({ ...filters, search: term, sort_by: sortBy, sort_order: sortOrder,
    limit: String(pageSize), offset: String(page * pageSize), include_total: "true" })
  const query = useQuery({
    queryKey: [...queryKey, "paginated", path, params.toString()], enabled,
    queryFn: async ({ signal }) => {
      const base = process.env.NEXT_PUBLIC_API_URL
      if (!base) throw new Error("API URL is not configured")
      const response = await sessionFetch(`${base}${path}?${params}`, { credentials: "include", signal })
      if (!response.ok) throw new Error(await response.text() || "Unable to load records")
      return validatePage<T>(await response.json(), pageSize, page * pageSize)
    },
  })
  if (query.isSuccess && !query.isFetching) {
    const valid = clampPage(page, query.data.total, pageSize)
    if (valid !== page) setPage(valid)
  }
  return { ...query, items: search.trim() === term ? query.data?.items ?? [] : [], searching: search.trim() !== term, search, setSearch, sortBy, sortOrder,
    setSort: (value: string) => { setSort(value); setPage(0) },
    setDirection: (value: string) => { setDirection(value); setPage(0) },
    pager: <CatalogPager page={page} onPage={setPage} total={query.data?.total ?? 0} pageSize={pageSize}
      loading={query.isFetching} onPageSize={size => { setSize(size); setPage(0) }} /> }
}

export function CollectionFilters({ collection, sorts, label = "Search records" }: {
  collection: { search: string; setSearch: (value: string) => void; sortBy: string; sortOrder: string;
    setSort: (value: string) => void; setDirection: (value: string) => void }
  sorts: Record<string, string>; label?: string
}) {
  return <div className="mb-3 flex flex-wrap gap-2">
    <Input aria-label={label} placeholder={label} value={collection.search} maxLength={200}
      onChange={event => collection.setSearch(event.target.value)} className="min-w-40 flex-1" />
    <NativeSelect aria-label="Sort by" value={collection.sortBy} onChange={event => collection.setSort(event.target.value)}>
      {Object.entries(sorts).map(([value, title]) => <option key={value} value={value}>{title}</option>)}
    </NativeSelect>
    <NativeSelect aria-label="Sort direction" value={collection.sortOrder} onChange={event => collection.setDirection(event.target.value)}>
      <option value="asc">Ascending</option><option value="desc">Descending</option>
    </NativeSelect>
  </div>
}
