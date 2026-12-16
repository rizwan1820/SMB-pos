import type { PageSize, SortOrder, PaginatedResponse } from "@/lib/pagination"
import { sessionFetch } from "@/components/session-cache"
import type {
  Supplier,
  SupplierFormState,
} from "@/app/(app)/suppliers/_lib/supplier-types"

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
    throw new Error(message || `Request failed for ${endpoint}.`)
  }

  return response.json()
}

export function supplierToForm(supplier: Supplier): SupplierFormState {
  return {
    name: supplier.name,
    contact_person: supplier.contact_person,
    phone: supplier.phone,
    email: supplier.email,
    address: supplier.address,
    notes: supplier.notes ?? "",
    status: supplier.status,
  }
}

function supplierPayload(form: SupplierFormState) {
  return {
    name: form.name.trim(),
    contact_person: form.contact_person.trim(),
    phone: form.phone.trim(),
    email: form.email.trim(),
    address: form.address.trim(),
    notes: form.notes.trim() || null,
    status: form.status,
  }
}

export async function getSuppliers(search: string, page: number, activeOnly = false) {
  const params = new URLSearchParams({ search, limit: "25", offset: String(page * 25), active_only: String(activeOnly) })
  return fetchJson<Supplier[]>(`/suppliers?${params}`)
}

export type SupplierSortField =
  | "name"
  | "contact_person"
  | "phone"
  | "email"
  | "status"

export async function getSuppliersPage(
  filters: {
    page: number
    pageSize: PageSize
    search: string
    sortBy: SupplierSortField
    sortOrder: SortOrder
    activeOnly?: boolean
  },
  signal?: AbortSignal,
) {
  const params = new URLSearchParams({
    limit: String(filters.pageSize),
    offset: String(filters.page * filters.pageSize),
    include_total: "true",
    sort_by: filters.sortBy,
    sort_order: filters.sortOrder,
    active_only: String(filters.activeOnly ?? false),
  })

  if (filters.search.trim()) {
    params.set("search", filters.search.trim())
  }

  const data = await fetchJson<PaginatedResponse<Supplier>>(
    `/suppliers?${params}`,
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
    throw new Error("Invalid supplier pagination response.")
  }

  return data
}

export async function createSupplier(form: SupplierFormState) {
  const { status: _status, ...createPayload } = supplierPayload(form)

  return fetchJson<Supplier>("/suppliers", {
    method: "POST",
    body: JSON.stringify(createPayload),
  })
}

export async function updateSupplier(supplierId: string, form: SupplierFormState) {
  return fetchJson<Supplier>(`/suppliers/${supplierId}`, {
    method: "PATCH",
    body: JSON.stringify(supplierPayload(form)),
  })
}

export async function archiveSupplier(supplierId: string) {
  return fetchJson<Supplier>(`/suppliers/${supplierId}/archive`, {
    method: "PATCH",
  })
}
