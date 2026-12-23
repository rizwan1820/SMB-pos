import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { sessionFetch } from "@/components/session-cache"
import {
  createSupplierCategory,
  updateSupplierCategory,
  archiveSupplierCategory,
  getSupplierCategoriesPage,
  getSupplierCategoryProfile,
  prepareSupplierCategoryCreation,
  SupplierRequestError,
} from "../app/(app)/suppliers/_lib/supplier-api"
import type { SupplierCategory } from "../app/(app)/suppliers/_lib/supplier-types"

vi.mock("@/components/session-cache", () => ({
  sessionFetch: vi.fn(),
}))

const request = vi.mocked(sessionFetch)
const base = "https://api.example.test"
const key = "11111111-1111-4111-8111-111111111111"

const category: SupplierCategory = {
  id: "category-1",
  name: "Electrical",
  status: "active",
  version: 4,
  created_at: "2026-12-17T00:00:00Z",
  updated_at: "2026-12-17T00:00:00Z",
}

function respond(data: unknown, status = 200) {
  request.mockResolvedValueOnce(
    new Response(JSON.stringify(data), {
      status,
      headers: { "Content-Type": "application/json" },
    }),
  )
}

beforeEach(() => {
  request.mockReset()
  vi.stubEnv("NEXT_PUBLIC_API_URL", base)
})

afterEach(() => {
  vi.unstubAllEnvs()
})

describe("Supplier category HTTP contracts", () => {
  it("creates categories with the correct endpoint and idempotency key", async () => {
    respond({ ...category, version: 1 }, 201)
    const body = prepareSupplierCategoryCreation(" Electrical ")

    await expect(createSupplierCategory(body, key)).resolves.toEqual({ ...category, version: 1 })

    expect(request).toHaveBeenCalledExactlyOnceWith(
      `${base}/supplier-categories`,
      {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": key,
        },
        body: JSON.stringify({ name: "Electrical" }),
      },
    )
  })

  it("preserves the supplied request key and body on retry", async () => {
    const body = prepareSupplierCategoryCreation("Electrical")
    request.mockRejectedValueOnce(new TypeError("Network failure"))
    respond({ ...category, version: 1 }, 201)

    await expect(createSupplierCategory(body, key)).rejects.toThrow()
    await expect(createSupplierCategory(body, key)).resolves.toEqual({ ...category, version: 1 })

    expect(request).toHaveBeenCalledTimes(2)
    expect(request.mock.calls[0]).toEqual(request.mock.calls[1])
  })

  it("updates only changed fields and the original version", async () => {
    respond({ ...category, name: "Sanitary", version: 5 })

    await updateSupplierCategory(category, " Sanitary ")

    expect(request).toHaveBeenCalledExactlyOnceWith(
      `${base}/supplier-categories/category-1`,
      {
        method: "PATCH",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: "Sanitary", version: 4 }),
      },
    )
  })

  it("archives using the dedicated endpoint and original version", async () => {
    respond({ ...category, status: "archived", version: 5 })

    await archiveSupplierCategory(category)

    expect(request).toHaveBeenCalledExactlyOnceWith(
      `${base}/supplier-categories/category-1/archive`,
      {
        method: "PATCH",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ version: 4 }),
      },
    )
  })

  it("does not send archived category mutations", async () => {
    const archived = { ...category, status: "archived" as const }

    await expect(updateSupplierCategory(archived, "New")).rejects.toThrow()
    await expect(archiveSupplierCategory(archived)).rejects.toThrow()

    expect(request).not.toHaveBeenCalled()
  })

  it("does not send invalid version mutations", async () => {
    const invalid = { ...category, version: 0 }

    await expect(updateSupplierCategory(invalid, "New")).rejects.toThrow()
    await expect(archiveSupplierCategory(invalid)).rejects.toThrow()

    expect(request).not.toHaveBeenCalled()
  })

  it("encodes category identifiers and forwards the read signal", async () => {
    respond({ ...category, id: "category/1" })
    const signal = new AbortController().signal

    await getSupplierCategoryProfile("category/1", signal)

    expect(request).toHaveBeenCalledExactlyOnceWith(
      `${base}/supplier-categories/category%2F1`,
      {
        signal,
      cache: "no-store",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
      },
    )
  })

  it("sends server-side pagination, sorting, search and status", async () => {
    const page = {
      items: [category],
      total: 51,
      limit: 25,
      offset: 50,
    }

    respond(page)

    await expect(getSupplierCategoriesPage({
      page: 2,
      pageSize: 25,
      search: " Electrical ",
      status: "active",
      sortBy: "created_at",
      sortOrder: "desc",
    })).resolves.toEqual(page)

    expect(request).toHaveBeenCalledTimes(1)

    const url = new URL(String(request.mock.calls[0][0]))

    expect(url.pathname).toBe("/supplier-categories")
    expect(Object.fromEntries(url.searchParams)).toEqual({
      limit: "25",
      offset: "50",
      include_total: "true",
      sort_by: "created_at",
      sort_order: "desc",
      search: "Electrical",
      status: "active",
    })
  })

  it("rejects an inconsistent pagination response", async () => {
    respond({
      items: [],
      total: 10,
      limit: 25,
      offset: 99,
    })

    await expect(getSupplierCategoriesPage({
      page: 0,
      pageSize: 25,
    })).rejects.toThrow("Invalid supplier category pagination response.")
  })
})

describe("Supplier category HTTP error contracts", () => {
  const body = prepareSupplierCategoryCreation("Electrical")

  it("identifies a confirmed duplicate category conflict", async () => {
    respond({ detail: "Supplier category name already exists" }, 409)

    await expect(createSupplierCategory(body, key)).rejects.toMatchObject({
      name: "SupplierRequestError",
      status: 409,
      code: "duplicate_category_name",
      message: "A category with this name already exists. Choose another name.",
    })
  })

  it("does not classify an idempotency conflict as a duplicate name", async () => {
    respond({ detail: "Idempotency request conflict" }, 409)

    await expect(createSupplierCategory(body, key)).rejects.toMatchObject({
      status: 409,
      code: undefined,
      message: "The record has changed or the request conflicts with existing data.",
    })
  })

  it("handles malformed conflict responses without exposing raw details", async () => {
    request.mockResolvedValueOnce(
      new Response("Internal confidential database details", {
        status: 409,
      }),
    )

    await expect(createSupplierCategory(body, key)).rejects.toMatchObject({
      status: 409,
      code: undefined,
      message: "The record has changed or the request conflicts with existing data.",
    })
  })

  it("does not classify update conflicts as creation duplicates", async () => {
    respond({ detail: "Supplier category name already exists" }, 409)

    await expect(updateSupplierCategory(category, "Sanitary")).rejects.toMatchObject({
      status: 409,
      code: undefined,
    })
  })

  it.each([
    [400, "Invalid supplier data."],
    [401, "Your session has expired."],
    [403, "You do not have permission for this operation."],
    [404, "Supplier or category not found."],
    [422, "Please check the submitted supplier details."],
    [500, "Unable to complete supplier request."],
    [503, "Unable to complete supplier request."],
  ])("sanitizes HTTP %s errors", async (status, message) => {
    respond({ detail: "Confidential internal information" }, status)

    await expect(createSupplierCategory(body, key)).rejects.toEqual(
      expect.objectContaining({
        name: "SupplierRequestError",
        status,
        message,
      }),
    )
  })

  it("returns a typed request error for authorization failures", async () => {
    respond({ detail: "Forbidden" }, 403)

    await expect(createSupplierCategory(body, key)).rejects.toBeInstanceOf(
      SupplierRequestError,
    )
  })
})
