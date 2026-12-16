export const PAGE_SIZES = [10, 25, 50, 100] as const

export type PageSize = (typeof PAGE_SIZES)[number]
export type SortOrder = "asc" | "desc"

export const DEFAULT_PAGE_SIZE: PageSize = 25

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  limit: number
  offset: number
}

export function validatePage<T>(data: unknown, limit: number, offset: number): PaginatedResponse<T> {
  const page = data as PaginatedResponse<T> | null
  if (!page || !Array.isArray(page.items) || page.items.length > limit ||
      !Number.isSafeInteger(page.total) || page.total < 0 || page.limit !== limit || page.offset !== offset) {
    throw new Error("Invalid pagination response")
  }
  return page
}

export function getPageCount(total: number, pageSize: PageSize) {
  return Math.max(1, Math.ceil(total / pageSize))
}

export function clampPage(page: number, total: number, pageSize: PageSize) {
  return Math.max(0, Math.min(page, getPageCount(total, pageSize) - 1))
}

export function getPageRange(page: number, total: number, pageSize: PageSize) {
  const offset = page * pageSize

  if (total === 0 || offset >= total) {
    return { start: 0, end: 0 }
  }

  return {
    start: offset + 1,
    end: Math.min(offset + pageSize, total),
  }
}
