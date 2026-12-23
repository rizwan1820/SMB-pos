import { validatePage } from "@/lib/pagination"
import { validateProductPricing } from "./product-validation"
import { sessionFetch } from "@/components/session-cache"
import type { PageSize, SortOrder, PaginatedResponse } from "@/lib/pagination"
import {
  Category,
  Product,
  ProductFormState,
} from "@/app/(app)/products/_lib/product-types"

import type {
  OpeningStockPayload,
  ProductWithOpeningResult,
} from "./product-types"

function apiUrl(endpoint: string) {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL

  if (!baseUrl) {
    throw new Error("NEXT_PUBLIC_API_URL is not configured.")
  }

  return `${baseUrl}${endpoint}`
}

export class ProductRequestError extends Error {
  constructor(message: string, readonly status: number) {
    super(message)
    this.name = "ProductRequestError"
  }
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

    throw new ProductRequestError(detail || `Request failed for ${endpoint}.`, response.status)
  }

  return response.json()
}

export function productToForm(product: Product): ProductFormState {
  return {
    category_id: product.category_id ?? "",
    brand_id: product.brand_id === undefined ? undefined : product.brand_id ?? "",
    unit_id: product.unit_id === undefined ? undefined : product.unit_id ?? "",
    size_id: product.size_id === undefined ? undefined : product.size_id ?? "",
    colour_id: product.colour_id === undefined ? undefined : product.colour_id ?? "",
    description: product.description === undefined ? undefined : product.description ?? "",
    model_number: product.model_number === undefined ? undefined : product.model_number ?? "",
    manufacturer_reference: product.manufacturer_reference === undefined ? undefined : product.manufacturer_reference ?? "",
    wholesale_price: product.wholesale_price === undefined
      ? undefined : product.wholesale_price === null
        ? "" : String(product.wholesale_price),
    name: product.name,
    sku: product.sku,
    barcode: product.barcode ?? "",
    cost_price: String(product.cost_price),
    selling_price: String(product.selling_price),
    tax_rate: String(product.tax_rate),
    low_stock_threshold: String(product.low_stock_threshold),
    status: product.status,
  }
}

function productPayload(form: ProductFormState) {
  const invalid = validateProductPricing(form)
  if (invalid) throw new Error(invalid)

  return {
    category_id: form.category_id || null,
    brand_id: form.brand_id === undefined ? undefined : form.brand_id || null,
    unit_id: form.unit_id === undefined ? undefined : form.unit_id || null,
    size_id: form.size_id === undefined ? undefined : form.size_id || null,
    colour_id: form.colour_id === undefined ? undefined : form.colour_id || null,
    description: form.description === undefined ? undefined : form.description.trim() || null,
    model_number: form.model_number === undefined ? undefined : form.model_number.trim() || null,
    manufacturer_reference: form.manufacturer_reference === undefined
      ? undefined : form.manufacturer_reference.trim() || null,
    wholesale_price: form.wholesale_price === undefined
      ? undefined : form.wholesale_price.trim() || null,
    name: form.name.trim(),
    sku: form.sku.trim(),
    barcode: form.barcode.trim() || null,
    cost_price: form.cost_price.trim() || "0",
    selling_price: form.selling_price.trim() || "0",
    tax_rate: form.tax_rate.trim(),
    low_stock_threshold: form.low_stock_threshold.trim() || "0",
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

  void _status

  const result = await fetchJson<Product>("/products", {
    method: "POST",
    body: JSON.stringify(createPayload),
  })

  if (!result?.id) {
    throw new Error("Product creation confirmation is incomplete.")
  }

  return result
}

export function prepareProductWithOpening(
  form: ProductFormState,
  opening: OpeningStockPayload,
) {
  const { status: _status, ...payload } = productPayload(form)
  void _status

  return JSON.stringify({
    ...payload,
    opening_stock: opening,
  })
}

export async function createProductWithOpening(
  body: string,
  idempotencyKey: string,
): Promise<ProductWithOpeningResult> {
  if (!idempotencyKey) {
    throw new Error("Opening stock requires an idempotency key.")
  }

  const result = await fetchJson<ProductWithOpeningResult>("/products", {
    method: "POST",
    headers: {
      "Idempotency-Key": idempotencyKey,
    },
    body,
  })

  if (!result?.product?.id || !result.opening_movement_id) {
    throw new Error("Unable to verify the opening stock result.")
  }

  return result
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


export type CatalogueResource =
  | "categories"
  | "brands"
  | "units"
  | "sizes"
  | "colours"

export type CatalogueAttribute = {
  id: string
  name: string
  status?: string
}

export async function resolveCatalogueAttributes(
  resource: CatalogueResource,
  ids: string[],
  signal?: AbortSignal,
) {
  const uniqueIds = [...new Set(ids.filter(Boolean))].sort()

  if (uniqueIds.length === 0) return []
  if (uniqueIds.length > 100) {
    throw new Error("Catalogue lookup exceeds its limit.")
  }

  const params = new URLSearchParams({ resource })
  uniqueIds.forEach(id => params.append("ids", id))

  const data = await fetchJson<CatalogueAttribute[]>(
    `/products/catalogue-lookup?${params}`,
    { signal },
  )

  if (!Array.isArray(data) || data.length > uniqueIds.length ||
      data.some(item =>
        !uniqueIds.includes(item.id) ||
        typeof item.name !== "string" ||
        !["active", "archived"].includes(item.status ?? "")
      )) {
    throw new Error("Invalid catalogue lookup response.")
  }

  return data
}

export async function getCataloguePage(
  resource: CatalogueResource,
  search: string,
  page: number,
  signal?: AbortSignal,
) {
  const params = new URLSearchParams({
    limit: "25",
    offset: String(page * 25),
    include_total: "true",
    sort_by: "name",
    sort_order: "asc",
    search: search.trim(),
  })

  if (resource !== "categories") {
    params.set("status", "active")
  }

  const endpoint = resource === "categories"
    ? "/categories"
    : `/catalogue/${resource}`

  const data = await fetchJson<PaginatedResponse<CatalogueAttribute>>(
    `${endpoint}?${params}`,
    { signal },
  )

  return validatePage<CatalogueAttribute>(data, 25, page * 25)
}

export async function createCatalogueAttribute(
  resource: CatalogueResource,
  name: string,
) {
  const endpoint = resource === "categories"
    ? "/categories"
    : `/catalogue/${resource}`

  return fetchJson<CatalogueAttribute>(endpoint, {
    method: "POST",
    body: JSON.stringify({ name: name.trim() }),
  })
}

export async function updateCatalogueAttribute(
  resource: CatalogueResource,
  id: string,
  name: string,
) {
  if (resource === "categories") {
    return updateCategory(id, name)
  }

  return fetchJson<CatalogueAttribute>(
    `/catalogue/${resource}/${id}`,
    {
      method: "PATCH",
      body: JSON.stringify({ name: name.trim() }),
    },
  )
}

export async function archiveCatalogueAttribute(
  resource: CatalogueResource,
  id: string,
) {
  if (resource === "categories") {
    return archiveCategory(id)
  }

  return fetchJson<CatalogueAttribute>(
    `/catalogue/${resource}/${id}/archive`,
    { method: "PATCH" },
  )
}
