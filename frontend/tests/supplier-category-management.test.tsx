import {
  clearCategoryRecovery,
} from "@/app/(app)/suppliers/_lib/supplier-category-recovery"

import { act } from "react"
import { createRoot, type Root } from "react-dom/client"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import SupplierCategoriesPage from "@/app/(app)/suppliers/categories/page"

import {
  createSupplierCategory,
  updateSupplierCategory,
  archiveSupplierCategory,
  SupplierRequestError,
  getSupplierCategoryProfile,
} from "@/app/(app)/suppliers/_lib/supplier-api"

import type {
  SupplierCategory,
} from "@/app/(app)/suppliers/_lib/supplier-types"

const state = vi.hoisted(() => ({
  grants: [] as string[],
  permissionFetching: false,
  permissionError: false,
  categoryFetching: false,
  categoryError: false,
  placeholder: false,
  generation: 0,
  totalOverride: null as number | null,
  refetch: vi.fn(),
  invalidate: vi.fn(),
}))

vi.mock("@/components/workspace-identity", () => ({
  useWorkspaceIdentity: () => ({
    id: "actor",
    business_id: "tenant",
    role_id: "role",
  }),
}))

vi.mock("@/components/session-cache", () => ({
  sessionFetch: vi.fn(),
  subscribeSessionRetirement: () => () => undefined,
  currentSessionGeneration: () => state.generation,
  assertCurrentSession: (generation: number) => {
    if (generation !== state.generation) {
      throw new Error("Session changed")
    }
  },
}))

vi.mock(
  "@/app/(app)/suppliers/_lib/supplier-api",
  async importOriginal => ({
    ...await importOriginal<
      typeof import("@/app/(app)/suppliers/_lib/supplier-api")
    >(),
    createSupplierCategory: vi.fn(),
    updateSupplierCategory: vi.fn(),
    archiveSupplierCategory: vi.fn(),
    getSupplierCategoryProfile: vi.fn(),
  }),
)

const active: SupplierCategory = {
  id: "category-1",
  name: "Electrical",
  status: "active",
  version: 4,
  created_at: "2026-12-17T00:00:00Z",
  updated_at: "2026-12-17T00:00:00Z",
}

const archived: SupplierCategory = {
  ...active,
  id: "category-2",
  name: "Old Category",
  status: "archived",
}

let records: SupplierCategory[]
let queryOptions: Record<string, unknown>[]

vi.mock("@tanstack/react-query", () => ({
  useQueryClient: () => ({
    invalidateQueries: state.invalidate,
    getQueryState: (key: readonly unknown[]) => {
      const expected = [
        "workspace-permissions",
        "actor",
        "tenant",
        "role",
      ]

      if (
        key.length !== expected.length ||
        !expected.every((value, index) => key[index] === value)
      ) {
        return undefined
      }

      return {
        data: state.grants,
        status: state.permissionError ? "error" : "success",
        fetchStatus: state.permissionFetching ? "fetching" : "idle",
      }
    },
  }),

  useQuery: (options: {
    queryKey: unknown[]
    enabled?: boolean
  }) => {
    if (options.queryKey[0] === "workspace-permissions") {
      return {
        data: state.grants,
        isSuccess: !state.permissionError,
        isFetching: state.permissionFetching,
        isPending: false,
        isError: state.permissionError,
        fetchStatus: state.permissionFetching
          ? "fetching"
          : "idle",
        refetch: vi.fn(),
      }
    }

    queryOptions.push(options)

    return {
      data: {
        items: records,
        total: state.totalOverride ?? records.length,
        limit: 25,
        offset: 0,
      },
      isSuccess: !state.categoryError,
      isFetching: state.categoryFetching,
      isError: state.categoryError,
      isPlaceholderData: state.placeholder,
      refetch: state.refetch,
    }
  },
}))

const create = vi.mocked(createSupplierCategory)
const update = vi.mocked(updateSupplierCategory)
const archive = vi.mocked(archiveSupplierCategory)

let host: HTMLDivElement
let root: Root

async function render() {
  await act(async () => {
    root.render(<SupplierCategoriesPage />)
  })
}

function findButton(label: string) {
  return Array.from(
    document.querySelectorAll<HTMLButtonElement>("button"),
  ).find(element =>
    element.getAttribute("aria-label") === label ||
    element.textContent?.trim() === label
  )
}

function button(label: string) {
  const element = findButton(label)
  if (!element) throw new Error(`Button not found: ${label}`)
  return element
}

async function click(label: string) {
  await act(async () => button(label).click())
}

async function enter(label: string, value: string) {
  const input = document.querySelector<HTMLInputElement>(
    `input[aria-label="${label}"]`,
  )

  if (!input) throw new Error(`Input not found: ${label}`)

  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(
      HTMLInputElement.prototype,
      "value",
    )?.set

    setter?.call(input, value)
    input.dispatchEvent(new Event("input", { bubbles: true }))
  })
}

function editInput() {
  return document.querySelector<HTMLInputElement>(
    'input[aria-label="Edit category name"]',
  )
}

beforeEach(async () => {
  clearCategoryRecovery()
  vi.resetAllMocks()

  state.grants = [
    "suppliers.read",
    "suppliers.category.manage",
  ]

  state.permissionFetching = false
  state.permissionError = false
  state.categoryFetching = false
  state.categoryError = false
  state.placeholder = false
  state.generation = 0
  state.totalOverride = null

  records = [{ ...active }, { ...archived }]
  queryOptions = []

  state.refetch.mockResolvedValue(undefined)
  state.invalidate.mockResolvedValue(undefined)

  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)

  host = document.createElement("div")
  document.body.appendChild(host)
  root = createRoot(host)

  await render()
})

afterEach(async () => {
  await act(async () => root.unmount())
  host.remove()
  vi.unstubAllGlobals()
})

describe("Supplier category management permissions", () => {
  it("denies directory access without read permission", async () => {
    state.grants = []
    await render()

    expect(host.textContent).not.toContain("Electrical")
    expect(findButton("Add Category")).toBeUndefined()
    expect(queryOptions.at(-1)?.enabled).toBe(false)
  })

  it("allows read-only access without mutation controls", async () => {
    state.grants = ["suppliers.read"]
    await render()

    expect(host.textContent).toContain("Electrical")
    expect(findButton("Add Category")).toBeUndefined()
    expect(findButton("Edit Electrical")).toBeUndefined()
    expect(findButton("Archive Electrical")).toBeUndefined()
  })

  it("preserves verified records but blocks mutations during permission refresh", async () => {
    await enter("New category name", "Sanitary")

    state.permissionFetching = true
    await render()

    expect(host.textContent).toContain("Electrical")
    expect(button("Add Category").disabled).toBe(true)
    expect(button("Edit Electrical").disabled).toBe(true)
    expect(button("Archive Electrical").disabled).toBe(true)

    await click("Add Category")
    await click("Edit Electrical")
    await click("Archive Electrical")

    expect(create).not.toHaveBeenCalled()
    expect(update).not.toHaveBeenCalled()
    expect(archive).not.toHaveBeenCalled()
    expect(editInput()).toBeNull()

    state.permissionFetching = false
    await render()

    expect(button("Add Category").disabled).toBe(false)
    expect(button("Edit Electrical").disabled).toBe(false)
    expect(button("Archive Electrical").disabled).toBe(false)

    expect(
      document.querySelector<HTMLInputElement>(
        'input[aria-label="New category name"]',
      )?.value,
    ).toBe("Sanitary")
  })

  it("hides cached records after permission verification failure", async () => {
    state.permissionError = true
    await render()

    expect(host.textContent).not.toContain("Electrical")
    expect(findButton("Edit Electrical")).toBeUndefined()
  })

  it("hides cached records during category refresh", async () => {
    state.categoryFetching = true
    await render()

    expect(host.textContent).not.toContain("Electrical")
    expect(findButton("Edit Electrical")).toBeUndefined()
  })

  it("does not expose placeholder category records", async () => {
    state.placeholder = true
    await render()

    expect(host.textContent).not.toContain("Electrical")
    expect(findButton("Edit Electrical")).toBeUndefined()
  })

  it("does not expose cached records after a category query failure", async () => {
    state.categoryError = true
    await render()

    expect(host.textContent).not.toContain("Electrical")
    expect(host.textContent).toContain(
      "Unable to load supplier categories",
    )
  })

  it("does not allow mutations of archived categories", () => {
    expect(host.textContent).toContain("Old Category")
    expect(findButton("Edit Old Category")).toBeUndefined()
    expect(findButton("Archive Old Category")).toBeUndefined()
  })

  it("discards editing drafts when permission is revoked", async () => {
    await click("Edit Electrical")
    expect(editInput()).not.toBeNull()

    state.grants = ["suppliers.read"]
    await render()

    expect(editInput()).toBeNull()

    state.grants.push("suppliers.category.manage")
    await render()

    expect(editInput()).toBeNull()
    expect(update).not.toHaveBeenCalled()
  })
})

describe("Supplier category management mutations", () => {
  it("creates a category and invalidates category queries", async () => {
    create.mockResolvedValueOnce({
      ...active,
      name: "Sanitary",
    })

    await enter("New category name", "Sanitary")
    await click("Add Category")

    expect(create).toHaveBeenCalledTimes(1)
    expect(JSON.parse(create.mock.calls[0][0])).toEqual({
      name: "Sanitary",
    })

    expect(state.invalidate).toHaveBeenCalledWith({
      queryKey: ["supplier-categories"],
    }, { throwOnError: true })

    expect(
      document.querySelector<HTMLInputElement>(
        'input[aria-label="New category name"]',
      )?.value,
    ).toBe("")
  })

  it("retries an uncertain creation with the original key and body", async () => {
    create.mockRejectedValueOnce(new Error("Network failure"))

    await enter("New category name", "Sanitary")
    await click("Add Category")

    expect(button("Add Category").disabled).toBe(true)
    expect(button("Edit Electrical").disabled).toBe(true)
    expect(button("Archive Electrical").disabled).toBe(true)

    create.mockResolvedValueOnce(active)
    await click("Retry Original Request")

    expect(create).toHaveBeenCalledTimes(2)
    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
    expect(findButton("Retry Original Request")).toBeUndefined()
  })

  it("updates using the original category version", async () => {
    update.mockResolvedValueOnce({
      ...active,
      name: "Lighting",
      version: 5,
    })

    await click("Edit Electrical")
    await enter("Edit category name", "Lighting")
    await click("Save")

    expect(update).toHaveBeenCalledExactlyOnceWith(
      active,
      "Lighting",
    )

    expect(editInput()).toBeNull()
  })

  it("blocks stale editing drafts after the category version changes", async () => {
    await click("Edit Electrical")
    await enter("Edit category name", "Lighting")

    records = [
      { ...active, version: 5 },
      archived,
    ]

    await render()

    expect(button("Save").disabled).toBe(true)
    expect(host.textContent).toContain(
      "Reload category before continuing",
    )

    await click("Save")
    expect(update).not.toHaveBeenCalled()

    await click("Discard Draft and Reload")

    expect(editInput()).toBeNull()
    expect(state.refetch).toHaveBeenCalledTimes(1)
  })

  it("blocks repeated updates after a server conflict", async () => {
    update.mockRejectedValueOnce(
      new SupplierRequestError(409, "Version conflict"),
    )

    await click("Edit Electrical")
    await enter("Edit category name", "Lighting")
    await click("Save")

    expect(button("Save").disabled).toBe(true)

    await click("Save")
    expect(update).toHaveBeenCalledTimes(1)

    vi.mocked(getSupplierCategoryProfile).mockRejectedValueOnce(new Error("Offline"))
    await click("Verify current category")
    expect(editInput()?.value).toBe("Lighting")
    expect(document.body.textContent).toContain("Verification failed")
    vi.mocked(getSupplierCategoryProfile).mockResolvedValueOnce({ ...active, name: "Lighting", version: 5 })
    await click("Verify current category")
    expect(editInput()?.value).toBe("Lighting")
    await click("I reviewed the current category; close draft")
    expect(editInput()).toBeNull()
    expect(state.refetch).toHaveBeenCalledTimes(1)
  })

  it("archives only after explicit confirmation", async () => {
    archive.mockResolvedValueOnce({
      ...active,
      status: "archived",
      version: 5,
    })

    await click("Archive Electrical")

    expect(archive).not.toHaveBeenCalled()
    expect(document.body.textContent).toContain(
      "Existing supplier associations will be retained.",
    )

    await click("Archive category")

    expect(archive).toHaveBeenCalledExactlyOnceWith(active)
    expect(findButton("Archive category")).toBeUndefined()
  })

  it("does not archive when confirmation is cancelled", async () => {
    await click("Archive Electrical")
    await click("Cancel")

    expect(archive).not.toHaveBeenCalled()
    expect(findButton("Archive category")).toBeUndefined()
  })

  it("blocks archive confirmation when the category version changes", async () => {
    await click("Archive Electrical")

    records = [
      { ...active, version: 5 },
      archived,
    ]

    await render()

    expect(button("Archive category").disabled).toBe(true)

    await click("Archive category")
    expect(archive).not.toHaveBeenCalled()
  })

  it("removes archive confirmation after permission revocation", async () => {
    await click("Archive Electrical")

    state.grants = ["suppliers.read"]
    await render()

    expect(findButton("Archive category")).toBeUndefined()

    state.grants.push("suppliers.category.manage")
    await render()

    expect(findButton("Archive category")).toBeUndefined()
    expect(archive).not.toHaveBeenCalled()
  })
})


function currentFilters() {
  const key = queryOptions.at(-1)?.queryKey as unknown[]
  return key[5] as {
    search: string
    status: string
    page: number
    pageSize: number
    sortBy: string
    sortOrder: string
  }
}

async function selectValue(label: string, value: string) {
  const element = document.querySelector<HTMLSelectElement>(
    `select[aria-label="${label}"]`,
  )

  if (!element) throw new Error(`Select not found: ${label}`)

  await act(async () => {
    element.value = value
    element.dispatchEvent(new Event("change", { bubbles: true }))
  })
}

describe("Supplier category pagination", () => {
  beforeEach(async () => {
    state.totalOverride = 126
    await render()
  })

  it("uses the default page size and server total", () => {
    expect(currentFilters()).toEqual({
      search: "",
      status: "",
      page: 0,
      pageSize: 25,
      sortBy: "name",
      sortOrder: "asc",
    })

    expect(host.textContent).toContain("Page 1 of 6")
    expect(button("Previous page").disabled).toBe(true)
    expect(button("First page").disabled).toBe(true)
    expect(button("Next page").disabled).toBe(false)
  })

  it("navigates between first, next, previous and last pages", async () => {
    await click("Next page")
    expect(currentFilters().page).toBe(1)

    await click("Previous page")
    expect(currentFilters().page).toBe(0)

    await click("Last page")
    expect(currentFilters().page).toBe(5)
    expect(button("Next page").disabled).toBe(true)
    expect(button("Last page").disabled).toBe(true)

    await click("First page")
    expect(currentFilters().page).toBe(0)
  })

  it("resets the page when page size changes", async () => {
    await click("Next page")
    await selectValue("Rows per page", "50")

    expect(currentFilters().page).toBe(0)
    expect(currentFilters().pageSize).toBe(50)
    expect(host.textContent).toContain("Page 1 of 3")
  })

  it("resets the page when status filtering changes", async () => {
    await click("Next page")
    await selectValue("Filter category status", "archived")

    expect(currentFilters().page).toBe(0)
    expect(currentFilters().status).toBe("archived")
  })

  it("debounces search and resets pagination", async () => {
    await click("Next page")

    vi.useFakeTimers()

    try {
      await enter("Search supplier categories", "  Electrical  ")

      expect(currentFilters().search).toBe("")
      expect(findButton("Edit Electrical")).toBeUndefined()

      await act(async () => {
        await vi.advanceTimersByTimeAsync(249)
      })

      expect(currentFilters().search).toBe("")

      await act(async () => {
        await vi.advanceTimersByTimeAsync(1)
      })

      expect(currentFilters().search).toBe("Electrical")
      expect(currentFilters().page).toBe(0)
    } finally {
      vi.useRealTimers()
    }
  })

  it("clears search and status filters and resets pagination", async () => {
    await selectValue("Filter category status", "active")
    await enter("Search supplier categories", "Electrical")

    await act(async () => {
      await new Promise(resolve => setTimeout(resolve, 300))
    })

    expect(currentFilters().search).toBe("Electrical")

    await click("Next page")
    await click("Clear filters")

    expect(currentFilters().search).toBe("")
    expect(currentFilters().status).toBe("")
    expect(currentFilters().page).toBe(0)
  })

  it("corrects an out-of-range page after the total decreases", async () => {
    await click("Last page")
    expect(currentFilters().page).toBe(5)

    state.totalOverride = 30
    await render()

    expect(currentFilters().page).toBe(1)
    expect(host.textContent).toContain("Page 2 of 2")

    state.totalOverride = 0
    records = []
    await render()

    expect(currentFilters().page).toBe(0)
    expect(host.textContent).toContain("No records")
    expect(button("Next page").disabled).toBe(true)
  })

  it("disables pagination controls while records are unverified", async () => {
    state.categoryFetching = true
    await render()

    expect(button("Next page").disabled).toBe(true)
    expect(button("Last page").disabled).toBe(true)

    expect(
      document.querySelector<HTMLSelectElement>(
        'select[aria-label="Rows per page"]',
      )?.disabled,
    ).toBe(true)

    state.categoryFetching = false
    await render()

    expect(button("Next page").disabled).toBe(false)
  })
})

describe("Live category permission protection", () => {
  it("blocks creation during live permission refresh", async () => {
    await enter("New category name", "Sanitary")

    state.permissionFetching = true

    await click("Add Category")

    expect(create).not.toHaveBeenCalled()
    expect(
      document.querySelector<HTMLInputElement>(
        'input[aria-label="New category name"]',
      )?.value,
    ).toBe("Sanitary")
  })

  it("blocks editing after live management permission revocation", async () => {
    await click("Edit Electrical")
    await enter("Edit category name", "Lighting")

    state.grants = ["suppliers.read"]

    await click("Save")

    expect(update).not.toHaveBeenCalled()
  })

  it("blocks archive confirmation during live permission refresh", async () => {
    await click("Archive Electrical")

    state.permissionFetching = true

    await click("Archive category")

    expect(archive).not.toHaveBeenCalled()
  })
})
