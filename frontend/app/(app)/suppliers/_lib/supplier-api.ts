import type { PageSize, SortOrder, PaginatedResponse } from "@/lib/pagination"
import { sessionFetch } from "@/components/session-cache"
import type {
  Supplier,
  SupplierProfile,
  SupplierFormState,
  SupplierCategory,
} from "@/app/(app)/suppliers/_lib/supplier-types"

function apiUrl(endpoint: string) {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL

  if (!baseUrl) {
    throw new Error("NEXT_PUBLIC_API_URL is not configured.")
  }

  return `${baseUrl}${endpoint}`
}

export class SupplierRequestError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    public readonly code?: "duplicate_category_name",
  ) {
    super(message)
    this.name = "SupplierRequestError"
  }
}

async function fetchJson<T>(endpoint: string, init?: RequestInit, expectedStatus?: number): Promise<T> {
  const response = await sessionFetch(apiUrl(endpoint), {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  })

  if (!response.ok) {
    const body = await response.text()

    if (
      endpoint === "/supplier-categories" &&
      init?.method === "POST" &&
      response.status === 409
    ) {
      let detail: unknown

      try {
        detail = JSON.parse(body)?.detail
      } catch {
        // Unknown response: preserve generic conflict handling.
      }

      if (detail === "Supplier category name already exists") {
        throw new SupplierRequestError(
          409,
          "A category with this name already exists. Choose another name.",
          "duplicate_category_name",
        )
      }
    }

    const messages: Record<number, string> = {
      400: "Invalid supplier data.",
      401: "Your session has expired.",
      403: "You do not have permission for this operation.",
      404: "Supplier or category not found.",
      409: "The record has changed or the request conflicts with existing data.",
      422: "Please check the submitted supplier details.",
    }

    throw new SupplierRequestError(
      response.status,
      messages[response.status] || "Unable to complete supplier request.",
    )
  }

  if (expectedStatus !== undefined && response.status !== expectedStatus) {
    throw new Error("Request completion could not be verified.")
  }
  return response.json()
}

export function supplierToForm(supplier: Supplier): SupplierFormState {
  return {
    name: supplier.name,
    category_id: supplier.category_id ?? "",
    alternative_phone: supplier.alternative_phone ?? "",
    city: supplier.city ?? "",
    province: supplier.province ?? "",
    country: supplier.country ?? "",
    postcode: supplier.postcode ?? "",
    tax_registration_status: supplier.tax_registration_status ?? "",
    payment_terms: supplier.payment_terms ?? "",
    cnic: "",
    ntn: "",
    strn: "",
    contact_person: supplier.contact_person ?? "",
    phone: supplier.phone ?? "",
    email: supplier.email ?? "",
    address: supplier.address ?? "",
    notes: supplier.notes ?? "",
    status: supplier.status,
  }
}

function supplierPayload(form: SupplierFormState) {
  return {
    name: form.name.trim(),
    ...(form.category_id !== undefined
      ? { category_id: form.category_id || null } : {}),
    ...(form.alternative_phone !== undefined
      ? { alternative_phone: form.alternative_phone.trim() || null } : {}),
    ...(form.city !== undefined
      ? { city: form.city.trim() || null } : {}),
    ...(form.province !== undefined
      ? { province: form.province.trim() || null } : {}),
    ...(form.country !== undefined
      ? { country: form.country.trim() || null } : {}),
    ...(form.postcode !== undefined
      ? { postcode: form.postcode.trim() || null } : {}),
    ...(form.tax_registration_status !== undefined
      ? { tax_registration_status: form.tax_registration_status.trim() || null } : {}),
    ...(form.payment_terms !== undefined
      ? { payment_terms: form.payment_terms.trim() || null } : {}),
    ...(form.cnic?.trim() ? { cnic: form.cnic.trim() } : {}),
    ...(form.ntn?.trim() ? { ntn: form.ntn.trim() } : {}),
    ...(form.strn?.trim() ? { strn: form.strn.trim() } : {}),
    contact_person: form.contact_person.trim() || null,
    phone: form.phone.trim() || null,
    email: form.email.trim() || null,
    address: form.address.trim() || null,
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
  | "city"
  | "created_at"
  | "updated_at"

export async function getSuppliersPage(
  filters: {
    page: number
    pageSize: PageSize
    search: string
    sortBy: SupplierSortField
    sortOrder: SortOrder
    activeOnly?: boolean
    status?: "active" | "inactive" | "archived"
    categoryId?: string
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

  if (filters.status) {
    params.set("status", filters.status)
  }

  if (filters.categoryId) {
    params.set("category_id", filters.categoryId)
  }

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

export type SupplierRegistrationResult = {
  supplier_code: string
  id: string
  status: "active" | "archived"
  version: number
  warnings: {
    code: "duplicate_name"
    message: string
  }[]
}

export function prepareSupplierRegistration(form: SupplierFormState) {
  const payload: Partial<ReturnType<typeof supplierPayload>> = supplierPayload(form)
  delete payload.status
  return JSON.stringify(payload)
}

export async function createSupplier(body: string, key: string) {
  const result = await fetchJson<SupplierRegistrationResult>("/suppliers", {
    method: "POST",
    headers: { "Idempotency-Key": key },
    body,
  }, 200)
  if (!result || typeof result.id !== "string" || !result.id.trim() ||
      typeof result.supplier_code !== "string" || !/^SUP-[0-9]{6,19}$/.test(result.supplier_code) ||
      result.status !== "active" || result.version !== 1 || !Array.isArray(result.warnings) ||
      result.warnings.some(w => !w || w.code !== "duplicate_name" || typeof w.message !== "string")) {
    throw new Error("Supplier registration response could not be verified.")
  }
  return result
}

export function prepareSupplierUpdate(
  original: Supplier,
  form: SupplierFormState,
) {
  const current: Partial<ReturnType<typeof supplierPayload>> = supplierPayload(form)
  const previous: Partial<ReturnType<typeof supplierPayload>> = supplierPayload(supplierToForm(original))
  delete current.status
  delete previous.status

  const baseline: Record<string, unknown> = previous
  const changes: Record<string, unknown> = {}

  for (const [key, value] of Object.entries(current)) {
    if (value !== baseline[key]) {
      changes[key] = value
    }
  }

  return { ...changes, version: original.version }
}

export async function updateSupplier(
  original: Supplier,
  form: SupplierFormState,
) {
  const payload = prepareSupplierUpdate(original, form)

  const result = await fetchJson<unknown>(`/suppliers/${original.id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  }, 200)
  validateSupplierUpdate(original, form, result)
  return result
}

const nullableSupplierFields = [
  "category_id", "contact_person", "phone", "alternative_phone", "email",
  "address", "city", "province", "country", "postcode", "tax_registration_status",
  "payment_terms", "notes", "cnic_masked", "ntn_masked", "strn_masked",
] as const

export function validateSupplierSnapshot(value: unknown): asserts value is Supplier {
  const row = value as Supplier | null
  if (!row || typeof row !== "object" || Array.isArray(row) ||
      typeof row.id !== "string" || !row.id ||
      typeof row.business_id !== "string" || !row.business_id ||
      typeof row.supplier_code !== "string" || !/^SUP-[0-9]{6,19}$/.test(row.supplier_code) ||
      typeof row.name !== "string" || !row.name.trim() ||
      !["active", "inactive", "archived"].includes(row.status) ||
      !Number.isSafeInteger(row.version) || row.version < 1 || row.version > 2147483647 ||
      typeof row.created_at !== "string" || !Number.isFinite(Date.parse(row.created_at)) ||
      typeof row.updated_at !== "string" || !Number.isFinite(Date.parse(row.updated_at)) ||
      nullableSupplierFields.some(key => row[key] !== null && typeof row[key] !== "string")) {
    throw new Error("Supplier response could not be verified.")
  }
}

export function validateSupplierUpdate(
  original: Supplier, form: SupplierFormState, result: unknown,
): asserts result is Supplier {
  validateSupplierSnapshot(result)
  const changes = prepareSupplierUpdate(original, form) as Record<string, unknown>
  const visible = Object.entries(changes).filter(([key]) =>
    !["version", "cnic", "ntn", "strn"].includes(key))
  const hidden = ["cnic", "ntn", "strn"].filter(key => key in changes)
  // A replacement tax identifier can equal the stored value; its masked
  // baseline cannot establish whether that replacement changes the record.
  const versions = visible.length ? [original.version + 1]
    : hidden.length ? [original.version, original.version + 1] : [original.version]
  const row = result as unknown as Record<string, unknown>
  const expected = Object.fromEntries(Object.keys(supplierPayload(supplierToForm(original)))
    .map(key => [key, (original as unknown as Record<string, unknown>)[key] ?? null]))
  Object.assign(expected, changes)
  const visibleMatches = Object.entries(expected).every(([key, value]) =>
    ["version", "cnic", "ntn", "strn", "status"].includes(key) || row[key] === value)
  const masksMatch = hidden.every(key => {
    const value = Array.from(String(changes[key]))
    const masked = value.length <= 4 ? "*".repeat(value.length)
      : "*".repeat(value.length - 4) + value.slice(-4).join("")
    return row[`${key}_masked`] === masked
  })
  if (original.status !== "active" || result.id !== original.id ||
      result.business_id !== original.business_id || result.supplier_code !== original.supplier_code ||
      result.status !== original.status || !versions.includes(result.version) ||
      !visibleMatches || !masksMatch) {
    throw new Error("Supplier update response could not be verified.")
  }
}

export async function archiveSupplier(
  supplierId: string,
  version: number,
) {
  const result = await fetchJson<Supplier>(`/suppliers/${supplierId}/archive`, {
    method: "PATCH",
    body: JSON.stringify({ version }),
  }, 200)
  validateSupplierSnapshot(result)
  if (result.id !== supplierId || result.status !== "archived" || result.version !== version + 1) {
    throw new Error("Supplier archive response could not be verified.")
  }
  return result
}

export async function getSupplierProfile(
  supplierId: string,
  signal?: AbortSignal,
) {
  return fetchJson<SupplierProfile>(`/suppliers/${supplierId}`, { signal, cache: "no-store" }, 200)
}

export async function reactivateSupplier(original: Supplier) {
  if (!["inactive", "archived"].includes(original.status) || !Number.isSafeInteger(original.version) ||
      original.version < 1 || original.version >= 2147483647) {
    throw new Error("Reload an inactive or archived supplier with a valid version before reactivating.")
  }
  const result = await fetchJson<Supplier>(
    `/suppliers/${encodeURIComponent(original.id)}/reactivate`,
    { method: "PATCH", body: JSON.stringify({ version: original.version }) },
    200,
  )
  if (!result || result.id !== original.id || result.supplier_code !== original.supplier_code ||
      result.status !== "active" || result.version !== original.version + 1 ||
      result.category_id !== original.category_id) {
    throw new Error("Reactivation response could not be verified. Reload the supplier.")
  }
  return result
}

export type SupplierCategorySortField =
  | "name"
  | "status"
  | "created_at"
  | "updated_at"

export async function getSupplierCategoriesPage(
  filters: {
    search?: string
    status?: "active" | "archived"
    page: number
    pageSize: PageSize
    sortBy?: SupplierCategorySortField
    sortOrder?: SortOrder
  },
  signal?: AbortSignal,
) {
  const params = new URLSearchParams({
    limit: String(filters.pageSize),
    offset: String(filters.page * filters.pageSize),
    include_total: "true",
    sort_by: filters.sortBy ?? "name",
    sort_order: filters.sortOrder ?? "asc",
  })

  if (filters.search?.trim()) {
    params.set("search", filters.search.trim())
  }

  if (filters.status) {
    params.set("status", filters.status)
  }

  const data = await fetchJson<PaginatedResponse<SupplierCategory>>(
    `/supplier-categories?${params}`,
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
    throw new Error("Invalid supplier category pagination response.")
  }

  return data
}


export async function getSupplierCategoryProfile(
  categoryId: string,
  signal?: AbortSignal,
) {
  const result = await fetchJson<SupplierCategory>(
    `/supplier-categories/${encodeURIComponent(categoryId)}`,
    { signal, cache: "no-store" }, 200,
  )
  validateCategorySnapshot(result)
  if (result.id !== categoryId) throw new Error("Category identity could not be verified.")
  return result
}


export async function getSupplierPermissions(
  signal?: AbortSignal,
): Promise<string[]> {
  const result = await fetchJson<{ permissions: unknown }>(
    "/me/permissions",
    { signal, cache: "no-store" },
  )

  if (
    !Array.isArray(result.permissions) ||
    !result.permissions.every(
      (permission: unknown) => typeof permission === "string",
    )
  ) {
    throw new Error("Invalid permission response.")
  }

  return result.permissions
}


export function prepareSupplierCategoryCreation(name: string) {
  const normalized = name.trim()

  if (!normalized || normalized.length > 100) {
    throw new Error(
      "Category name must contain between 1 and 100 characters."
    )
  }

  return JSON.stringify({ name: normalized })
}

function validateSupplierCategoryVersion(version: number) {
  if (
    !Number.isSafeInteger(version) ||
    version < 1 ||
    version > 2147483647
  ) {
    throw new Error("Invalid supplier category version.")
  }
}

export async function createSupplierCategory(
  body: string,
  key: string,
) {
  const result = await fetchJson<SupplierCategory>("/supplier-categories", {
    method: "POST",
    headers: { "Idempotency-Key": key },
    body,
  }, 201)
  validateCategorySnapshot(result)
  if (result.name !== JSON.parse(body).name || result.status !== "active" || result.version !== 1) {
    throw new Error("Category registration response could not be verified.")
  }
  return result
}

export function prepareSupplierCategoryUpdate(
  original: SupplierCategory,
  name: string,
) {
  if (original.status !== "active") {
    throw new Error("Archived categories cannot be edited.")
  }

  validateSupplierCategoryVersion(original.version)

  const normalized = name.trim()

  if (!normalized || normalized.length > 100) {
    throw new Error(
      "Category name must contain between 1 and 100 characters."
    )
  }

  return {
    ...(normalized !== original.name
      ? { name: normalized }
      : {}),
    version: original.version,
  }
}

export async function updateSupplierCategory(
  original: SupplierCategory,
  name: string,
) {
  const payload = prepareSupplierCategoryUpdate(original, name)

  const result = await fetchJson<SupplierCategory>(
    `/supplier-categories/${encodeURIComponent(original.id)}`,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
    }, 200,
  )
  validateCategorySnapshot(result)
  if (result.id !== original.id || result.name !== name.trim() || result.status !== "active" ||
      result.version !== original.version + (name.trim() === original.name ? 0 : 1)) {
    throw new Error("Category update response could not be verified.")
  }
  return result
}

export async function archiveSupplierCategory(
  original: SupplierCategory,
) {
  if (original.status !== "active") {
    throw new Error("This category is already archived.")
  }

  validateSupplierCategoryVersion(original.version)

  const result = await fetchJson<SupplierCategory>(
    `/supplier-categories/${encodeURIComponent(original.id)}/archive`,
    {
      method: "PATCH",
      body: JSON.stringify({ version: original.version }),
    }, 200,
  )
  validateCategorySnapshot(result)
  if (result.id !== original.id || result.name !== original.name || result.status !== "archived" ||
      result.version !== original.version + 1) {
    throw new Error("Category archive response could not be verified.")
  }
  return result
}


export function validateCategorySnapshot(value: unknown): asserts value is SupplierCategory {
  const row = value as SupplierCategory | null
  if (!row || typeof row !== "object" || Array.isArray(row) ||
      typeof row.id !== "string" || !row.id.trim() ||
      typeof row.name !== "string" || !row.name.trim() || row.name.length > 100 ||
      !["active", "archived"].includes(row.status) ||
      !Number.isSafeInteger(row.version) || row.version < 1 || row.version > 2147483647 ||
      typeof row.created_at !== "string" || !Number.isFinite(Date.parse(row.created_at)) ||
      typeof row.updated_at !== "string" || !Number.isFinite(Date.parse(row.updated_at))) {
    throw new Error("Category response could not be verified.")
  }
}
