import { validatePage } from "@/lib/pagination"
import { sessionFetch } from "@/components/session-cache"
import type { PageSize, SortOrder, PaginatedResponse } from "@/lib/pagination"
import type {
  Customer,
  CustomerFormState,
  CustomerProfile,
} from "@/app/(app)/customers/_lib/customer-types"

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

export function customerToForm(customer: Customer): CustomerFormState {
  return {
    name: customer.name,
    phone: customer.phone ?? "",
    email: customer.email ?? "",
    address: customer.address ?? "",
    customer_type: customer.customer_type ?? "individual",
    notes: customer.notes ?? "",
    status: customer.status,
  }
}

function customerPayload(form: CustomerFormState) {
  return {
    name: form.name.trim(),
    phone: form.phone.trim() || null,
    email: form.email.trim() || null,
    address: form.address.trim() || null,
    customer_type: form.customer_type,
    notes: form.notes.trim() || null,
    status: form.status,
  }
}

export async function getCustomers(search: string, page: number, activeOnly = false) {
  const params = new URLSearchParams({ limit: "25", offset: String(page * 25), active_only: String(activeOnly) })

  if (search.trim()) {
    params.set("search", search.trim())
  }

  const query = params.toString()

  return fetchJson<Customer[]>(`/customers${query ? `?${query}` : ""}`)
}

export async function createCustomer(form: CustomerFormState) {
  const { status: _status, ...createPayload } = customerPayload(form)

  return fetchJson<Customer>("/customers", {
    method: "POST",
    body: JSON.stringify(createPayload),
  })
}

export async function updateCustomer(customerId: string, form: CustomerFormState) {
  return fetchJson<Customer>(`/customers/${customerId}`, {
    method: "PATCH",
    body: JSON.stringify(customerPayload(form)),
  })
}

export async function archiveCustomer(customerId: string) {
  return fetchJson<Customer>(`/customers/${customerId}/archive`, {
    method: "PATCH",
  })
}

export async function getCustomerProfile(customerId: string, orderPage = 0, returnPage = 0) {
  return fetchJson<CustomerProfile>(`/customers/${customerId}/profile?limit=25&order_offset=${orderPage * 25}&return_offset=${returnPage * 25}`)
}

export type CustomerSortField = "name" | "phone" | "email" | "customer_type" | "status"

export async function getCustomersPage(filters: {
  page: number
  pageSize: PageSize
  search: string
  sortBy: CustomerSortField
  sortOrder: SortOrder
  activeOnly?: boolean
}, signal?: AbortSignal) {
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

  const data = await fetchJson<PaginatedResponse<Customer>>(
    `/customers?${params.toString()}`,
    { signal },
  )
  return validatePage<Customer>(data, filters.pageSize, filters.page * filters.pageSize)
}

export async function getCustomerProfilePage(customerId: string, params: URLSearchParams, signal?: AbortSignal) {
  const data = await fetchJson<Omit<CustomerProfile, "orders"> & {
    order_pagination: { total: number; limit: number; offset: number };
    return_pagination: { total: number; limit: number; offset: number };
    orders: (CustomerProfile["orders"][number] & { payments: { id: string; method: string; status: string }[] })[];
  }>(`/customers/${customerId}/profile?${params}`, { signal })
  validatePage({ ...data.order_pagination, items: data.orders }, Number(params.get("limit")), Number(params.get("order_offset")))
  validatePage({ ...data.return_pagination, items: data.returns }, Number(params.get("limit")), Number(params.get("return_offset")))
  return data
}
