"use client"

import { ChevronsLeft, ChevronLeft, ChevronRight, ChevronsRight } from "lucide-react"
import { Button } from "./button"
import { NativeSelect } from "./native-select"
import {
  PAGE_SIZES,
  DEFAULT_PAGE_SIZE,
  getPageCount,
  getPageRange,
  type PageSize,
} from "@/lib/pagination"

type BaseProps = {
  page: number
  onPage: (page: number) => void
  loading?: boolean
}

type LegacyProps = BaseProps & {
  count: number
  total?: never
  pageSize?: never
  onPageSize?: never
}

type PaginatedProps = BaseProps & {
  total: number
  pageSize: PageSize
  onPageSize: (size: PageSize) => void
  count?: never
}

type CatalogPagerProps = LegacyProps | PaginatedProps

export function CatalogPager(props: CatalogPagerProps) {
  const { page, onPage, loading = false } = props

  if (props.total === undefined) {
    return (
      <div className="flex items-center gap-2">
        <Button type="button" variant="outline" disabled={loading || !page} onClick={() => onPage(page - 1)}>
          Previous
        </Button>
        <span>Page {page + 1}</span>
        <Button type="button" variant="outline" disabled={loading || props.count < DEFAULT_PAGE_SIZE} onClick={() => onPage(page + 1)}>
          Next
        </Button>
      </div>
    )
  }

  const { total, pageSize, onPageSize } = props
  const pageCount = getPageCount(total, pageSize)
  const { start, end } = getPageRange(page, total, pageSize)
  const atStart = page <= 0
  const atEnd = page >= pageCount - 1

  return (
    <nav
      aria-label="Table pagination"
      aria-busy={loading || undefined}
      className="flex flex-wrap items-center justify-between gap-3 border-t border-border px-4 py-3 text-sm"
    >
      <span className="text-muted-foreground tabular-nums" aria-live="polite">
        {loading
          ? "Loading records..."
          : total === 0
            ? "No records"
            : start === 0
              ? `${total.toLocaleString()} records`
              : `Showing ${start.toLocaleString()}-${end.toLocaleString()} of ${total.toLocaleString()} records`}
      </span>

      <div className="flex flex-wrap items-center gap-3">
        <label className="flex items-center gap-2">
          <span>Rows per page</span>
          <NativeSelect
            aria-label="Rows per page"
            value={pageSize}
            disabled={loading}
            className="w-20"
            onChange={(event) => {
              const size = Number(event.target.value) as PageSize
              if (PAGE_SIZES.includes(size)) onPageSize(size)
            }}
          >
            {PAGE_SIZES.map((size) => (
              <option key={size} value={size}>{size}</option>
            ))}
          </NativeSelect>
        </label>

        <span className="whitespace-nowrap tabular-nums">
          Page {Math.min(page + 1, pageCount)} of {pageCount}
        </span>

        <div className="flex items-center gap-1">
          <Button type="button" variant="outline" size="icon"
            aria-label="First page" disabled={loading || atStart}
            onClick={() => onPage(0)}>
            <ChevronsLeft aria-hidden="true" />
          </Button>
          <Button type="button" variant="outline" size="icon"
            aria-label="Previous page" disabled={loading || atStart}
            onClick={() => onPage(page - 1)}>
            <ChevronLeft aria-hidden="true" />
          </Button>
          <Button type="button" variant="outline" size="icon"
            aria-label="Next page" disabled={loading || atEnd}
            onClick={() => onPage(page + 1)}>
            <ChevronRight aria-hidden="true" />
          </Button>
          <Button type="button" variant="outline" size="icon"
            aria-label="Last page" disabled={loading || atEnd}
            onClick={() => onPage(pageCount - 1)}>
            <ChevronsRight aria-hidden="true" />
          </Button>
        </div>
      </div>
    </nav>
  )
}
