import { validatePage } from "@/lib/pagination"
import { sessionFetch } from "@/components/session-cache"
import type { PageSize, SortOrder, PaginatedResponse } from "@/lib/pagination"
import {
  Category,
  Product,
  ProductFormState,
} from "@/app/(app)/products/_lib/product-types"

function apiUrl(endpoint: string) {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL

  if (!baseUrl) {
    throw new Error("NEXT_PUBLIC_API_URL is not configured.")
  }

  return `${baseUrl}${endpoint}`
}

async function fetchJson<T>(endpoint: string, init?: RequestInit): Promise<T> {
  const response = await sessionFetch(apiUrl(endpoint), {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  })

  if (!response.ok) {
    const message = await response.text()
    let detail = message

    try {
      const body = JSON.parse(message)
      if (typeof body?.detail === "string") {
        detail = body.detail
      }
    } catch {
      // Preserve non-JSON error responses.
    }

    throw new Error(detail || `Request failed for ${endpoint}.`)
  }

  return response.json()
}

export function productToForm(product: Product): ProductFormState {
  return {
    category_id: product.category_id,
    name: product.name,
    sku: product.sku,
    barcode: product.barcode,
    cost_price: String(product.cost_price),
    selling_price: String(product.selling_price),
    tax_rate: String(product.tax_rate),
    low_stock_threshold: String(product.low_stock_threshold),
    status: product.status,
  }
}

function productPayload(form: ProductFormState) {
  return {
    category_id: form.category_id,
    name: form.name.trim(),
    sku: form.sku.trim(),
    barcode: form.barcode.trim(),
    cost_price: form.cost_price,
    selling_price: form.selling_price,
    tax_rate: form.tax_rate,
    low_stock_threshold: Number(form.low_stock_threshold || 0),
    status: form.status,
  }
}


export async function getCategories() {
  return fetchJson<Category[]>("/categories")
}

export type CategorySortField = "name" | "status"

export async function getCategoriesPage(
  filters: {
    page: number
    pageSize: PageSize
    search: string
    sortBy: CategorySortField
    sortOrder: SortOrder
  },
  signal?: AbortSignal,
) {
  const params = new URLSearchParams({
    limit: String(filters.pageSize),
    offset: String(filters.page * filters.pageSize),
    include_total: "true",
    sort_by: filters.sortBy,
    sort_order: filters.sortOrder,
  })

  if (filters.search.trim()) {
    params.set("search", filters.search.trim())
  }

  const data = await fetchJson<PaginatedResponse<Category>>(
    `/categories?${params}`,
    { signal },
  )

  if (
    !data ||
    !Array.isArray(data.items) ||
        data.items.length > data.limit ||
    !Number.isSafeInteger(data.total) ||
    data.total < 0 ||
    data.limit !== filters.pageSize ||
    data.offset !== filters.page * filters.pageSize
  ) {
    throw new Error("Invalid category pagination response.")
  }

  return data
}

export async function createCategory(name: string) {
  return fetchJson<Category>("/categories", {
    method: "POST",
    body: JSON.stringify({ name: name.trim() }),
  })
}

export async function updateCategory(categoryId: string, name: string) {
  return fetchJson<Category>(`/categories/${categoryId}`, {
    method: "PATCH",
    body: JSON.stringify({ name: name.trim() }),
  })
}

export async function archiveCategory(categoryId: string) {
  return fetchJson<Category>(`/categories/${categoryId}/archive`, {
    method: "PATCH",
  })
}

export async function getProducts(filters: {
  page: number
  search: string
  categoryId: string
  status: string
}) {
  const params = new URLSearchParams({ limit: "25", offset: String(filters.page * 25) })

  if (filters.search.trim()) {
    params.set("search", filters.search.trim())
  }

  if (filters.categoryId !== "all") {
    params.set("category_id", filters.categoryId)
  }

  if (filters.status !== "all") {
    params.set("status", filters.status)
  }

  const query = params.toString()

  return fetchJson<Product[]>(`/products${query ? `?${query}` : ""}`)
}

export async function createProduct(form: ProductFormState) {
  const { status: _status, ...createPayload } = productPayload(form)

  return fetchJson<Product>("/products", {
    method: "POST",
    body: JSON.stringify(createPayload),
  })
}

export async function updateProduct(productId: string, form: ProductFormState) {
  return fetchJson<Product>(`/products/${productId}`, {
    method: "PATCH",
    body: JSON.stringify(productPayload(form)),
  })
}

export async function archiveProduct(productId: string) {
  return fetchJson<Product>(`/products/${productId}/archive`, {
    method: "PATCH",
  })
}

export type ProductSortField = "name" | "sku" | "cost_price" | "selling_price" | "status"

export async function getProductsPage(filters: {
  page: number
  pageSize: PageSize
  search: string
  categoryId: string
  status: string
  sortBy: ProductSortField
  sortOrder: SortOrder
}, signal?: AbortSignal) {
  const params = new URLSearchParams({
    limit: String(filters.pageSize),
    offset: String(filters.page * filters.pageSize),
    include_total: "true",
    include_permissions: "true",
    sort_by: filters.sortBy,
    sort_order: filters.sortOrder,
  })

  if (filters.search.trim()) {
    params.set("search", filters.search.trim())
  }

  if (filters.categoryId !== "all") {
    params.set("category_id", filters.categoryId)
  }

  if (filters.status !== "all") {
    params.set("status", filters.status)
  }

  const data = await fetchJson<PaginatedResponse<Product> & { permissions: string[] }>(
    `/products?${params.toString()}`,
    { signal },
  )
  const page = validatePage<Product>(data, filters.pageSize, filters.page * filters.pageSize)
  if (!Array.isArray(data.permissions) || !data.permissions.every(value => typeof value === "string")) {
    throw new Error("Product permissions unavailable")
  }
  return { ...page, permissions: data.permissions }
}
