import { act } from "react"
import type { Supplier } from "@/app/(app)/suppliers/_lib/supplier-types"
import { createRoot, type Root } from "react-dom/client"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import SuppliersPage from "@/app/(app)/suppliers/page"
import {
  createSupplier,
  archiveSupplier,
  SupplierRequestError,
} from "@/app/(app)/suppliers/_lib/supplier-api"

import type {
  SupplierRegistrationResult,
} from "@/app/(app)/suppliers/_lib/supplier-api"

const state = vi.hoisted(() => ({
  grants: [] as string[],
  permissionFetching: false,
  permissionError: false,
  generation: 0,
  actor: "actor-1",
  records: [] as Supplier[],
  fetching: false,
  placeholder: false,
  invalidate: vi.fn(),
  refetch: vi.fn(),
}))

vi.mock("@/components/workspace-identity", () => ({
  useWorkspaceIdentity: () => ({
    id: state.actor,
    business_id: "tenant-1",
    role_id: "role-1",
  }),
}))

vi.mock("@/components/session-cache", () => ({
  sessionFetch: vi.fn(),
  subscribeSessionRetirement: () => () => undefined,
  currentSessionGeneration: () => state.generation,
  assertCurrentSession: (expected: number) => {
    if (expected !== state.generation) {
      throw new Error("Session changed")
    }
  },
}))

vi.mock("@tanstack/react-query", () => ({
  useQueryClient: () => ({
    invalidateQueries: state.invalidate,
    getQueryState: (key: readonly unknown[]) => {
      const expected = [
        "workspace-permissions",
        state.actor,
        "tenant-1",
        "role-1",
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
  useQuery: (options: { queryKey: unknown[] }) => {
    if (options.queryKey[0] === "workspace-permissions") {
      return {
        data: state.grants,
        isSuccess: !state.permissionError,
        isFetching: state.permissionFetching,
        isError: state.permissionError,
        isPending: false,
        fetchStatus: state.permissionFetching ? "fetching" : "idle",
        refetch: vi.fn(),
      }
    }

    return {
      data: {
        items: state.records,
        total: state.records.length,
        limit: 25,
        offset: 0,
      },
      isSuccess: true,
      isFetching: state.fetching,
      isLoading: false,
      isError: false,
      isPlaceholderData: state.placeholder,
      refetch: state.refetch,
    }
  },
}))

vi.mock(
  "@/app/(app)/suppliers/_lib/supplier-api",
  async importOriginal => ({
    ...await importOriginal<
      typeof import("@/app/(app)/suppliers/_lib/supplier-api")
    >(),
    createSupplier: vi.fn(),
    archiveSupplier: vi.fn(),
  }),
)

vi.mock(
  "@/app/(app)/suppliers/_components/supplier-category-picker",
  () => ({
    SupplierCategoryPicker: ({
      label,
      onChange,
    }: {
      label: string
      onChange: (value: string) => void
    }) => (
      <button
        type="button"
        onClick={() => onChange("category-1")}
      >
        {label}
      </button>
    ),
  }),
)

const create = vi.mocked(createSupplier)

const result: SupplierRegistrationResult = {
  id: "supplier-1",
  supplier_code: "SUP-000001",
  status: "active",
  version: 1,
  warnings: [],
}

let host: HTMLDivElement
let root: Root

async function render() {
  await act(async () => {
    root.render(<SuppliersPage />)
  })
}

function findButton(label: string) {
  return Array.from(
    document.querySelectorAll<HTMLButtonElement>("button"),
  ).find(element => element.textContent?.trim() === label)
}

function button(label: string) {
  const element = findButton(label)
  if (!element) throw new Error(`Button not found: ${label}`)
  return element
}

async function click(label: string) {
  await act(async () => button(label).click())
}

async function enterName(value: string) {
  const input = document.querySelector<HTMLInputElement>(
    "#supplier-name",
  )

  if (!input) throw new Error("Supplier name input not found")

  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(
      HTMLInputElement.prototype,
      "value",
    )?.set

    setter?.call(input, value)
    input.dispatchEvent(new Event("input", { bubbles: true }))
  })
}

async function openRegistration(name = "Test Supplier") {
  await click("Add Supplier")
  await enterName(name)
}

async function uncertainRegistration() {
  create.mockRejectedValueOnce(new Error("Network failure"))

  await openRegistration()
  await click("Create Supplier")
}

beforeEach(async () => {
  vi.resetAllMocks()

  state.grants = ["suppliers.read", "suppliers.archive"]
  state.records = [{ ...active }]
  state.fetching = false
  state.placeholder = false
  state.permissionFetching = false
  state.permissionError = false
  state.generation = 0
  state.actor = "actor-1"
  state.invalidate.mockResolvedValue(undefined)
  state.refetch.mockResolvedValue({
    isSuccess: true,
    isError: false,
    isPlaceholderData: false,
    data: {
      items: state.records,
      total: state.records.length,
      limit: 25,
      offset: 0,
    },
  })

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


const archive = vi.mocked(archiveSupplier)

const active = {
  id: "supplier-1",
  supplier_code: "SUP-000001",
  business_id: "tenant-1",
  name: "Test Supplier",
  status: "active",
  version: 4,
  country: "PK",
  created_at: "2026-12-17T00:00:00Z",
  updated_at: "2026-12-17T00:00:00Z",
} as Supplier

const archived: Supplier = {
  ...active,
  status: "archived",
  version: 5,
}

function archiveButton() {
  return Array.from(
    host.querySelectorAll<HTMLButtonElement>("button"),
  ).find(element =>
    /archive/i.test([
      element.textContent,
      element.getAttribute("aria-label"),
      element.getAttribute("title"),
    ].join(" ")),
  )
}

async function openArchive() {
  const element = archiveButton()
  if (!element) throw new Error("Archive action not found")
  await act(async () => element.click())
}

function confirmation() {
  return document.querySelector<HTMLElement>(
    '[role="alertdialog"]',
  )
}

function confirmButton() {
  const element = Array.from(
    confirmation()?.querySelectorAll<HTMLButtonElement>(
      "button",
    ) ?? [],
  ).find(element =>
    /archive/i.test(element.textContent ?? ""),
  )
  if (!element) throw new Error("Confirmation button missing")
  return element
}

async function confirm() {
  await act(async () => confirmButton().click())
}

describe("Supplier archive recovery", () => {
  it("displays permanent codes for active and archived suppliers", async () => {
    expect(host.textContent).toContain("Supplier Code")
    expect(host.textContent).toContain(active.supplier_code)

    state.records = [archived]
    await render()

    expect(host.textContent).toContain(active.supplier_code)
  })

  it("hides archive without permission", async () => {
    state.grants = ["suppliers.read"]
    await render()
    expect(archiveButton()).toBeUndefined()
  })

  it("requires explicit confirmation", async () => {
    await openArchive()
    expect(confirmation()).not.toBeNull()
    expect(archive).not.toHaveBeenCalled()
  })

  it("cancels without mutation", async () => {
    await openArchive()
    await click("Cancel")
    expect(archive).not.toHaveBeenCalled()
  })

  it("archives with the correct version", async () => {
    archive.mockResolvedValueOnce(archived)
    await openArchive()
    await confirm()
    expect(archive).toHaveBeenCalledExactlyOnceWith(
      active.id, active.version,
    )
    expect(state.invalidate).toHaveBeenCalled()
  })

  it("rejects stale versions", async () => {
    await openArchive()
    state.records = [{ ...active, version: 5 }]
    await render()
    await confirm()
    expect(archive).not.toHaveBeenCalled()
  })

  it("clears confirmation after permission revocation", async () => {
    await openArchive()
    state.grants = ["suppliers.read"]
    await render()
    expect(confirmation()).toBeNull()
    expect(archive).not.toHaveBeenCalled()
  })

  it("clears confirmation after session change", async () => {
    await openArchive()
    state.generation += 1
    await render()
    expect(confirmation()).toBeNull()
  })

  it("handles version conflicts", async () => {
    archive.mockRejectedValueOnce(
      new SupplierRequestError(409, "Version conflict"),
    )
    await openArchive()
    await confirm()
    expect(host.textContent).toContain(
      "Review the latest record before archiving again.",
    )
  })

  it("handles uncertain responses", async () => {
    archive.mockRejectedValueOnce(new Error("Network failure"))
    await openArchive()
    await confirm()
    expect(host.textContent).toContain(
      "Archiving could not be confirmed.",
    )
  })

  it("blocks concurrent submissions", async () => {
    let resolve!: (value: Supplier) => void

    archive.mockReturnValueOnce(
      new Promise<Supplier>(done => { resolve = done }),
    )

    await openArchive()
    const element = confirmButton()

    await act(async () => {
      element.click()
      element.click()
    })

    expect(archive).toHaveBeenCalledTimes(1)
    await act(async () => resolve(archived))
  })
})

describe("Supplier archive edge cases", () => {
  it("allows authorized archiving of a historical inactive supplier", async () => {
    const inactive = {
      ...state.records[0],
      status: "inactive",
    } as Supplier

    state.records = [inactive]
    archive.mockResolvedValueOnce({
      ...inactive,
      status: "archived",
      version: inactive.version + 1,
    })

    await render()

    expect(archiveButton()?.disabled).toBe(false)

    await openArchive()
    expect(archive).not.toHaveBeenCalled()

    await confirm()

    expect(archive).toHaveBeenCalledExactlyOnceWith(
      inactive.id,
      inactive.version,
    )
  })

  it("rejects archive confirmation after inactive status changes", async () => {
    const inactive = {
      ...state.records[0],
      status: "inactive",
    } as Supplier

    state.records = [inactive]
    await render()
    await openArchive()

    state.records = [{ ...inactive, status: "active" }]
    await render()
    await confirm()

    expect(archive).not.toHaveBeenCalled()
  })

  it("requires directory read permission", async () => {
    state.grants = ["suppliers.archive"]
    await render()
    expect(archiveButton()).toBeUndefined()
    expect(archive).not.toHaveBeenCalled()
  })

  it("does not allow archiving archived suppliers", async () => {
    state.records = [archived]
    await render()

    const element = archiveButton()

    expect(element).toBeDefined()
    expect(element?.disabled).toBe(true)

    await act(async () => element?.click())

    expect(confirmation()).toBeNull()
    expect(archive).not.toHaveBeenCalled()
  })

  it("rejects a supplier missing from current results", async () => {
    await openArchive()
    state.records = []
    await render()
    await confirm()
    expect(archive).not.toHaveBeenCalled()
  })

  it("rejects confirmation during directory refresh", async () => {
    await openArchive()
    state.fetching = true
    await render()
    await confirm()
    expect(archive).not.toHaveBeenCalled()
  })

  it("rejects placeholder directory records", async () => {
    await openArchive()
    state.placeholder = true
    await render()
    await confirm()
    expect(archive).not.toHaveBeenCalled()
  })

  it("clears confirmation after actor change", async () => {
    await openArchive()
    state.actor = "actor-2"
    await render()
    expect(confirmation()).toBeNull()
    expect(archive).not.toHaveBeenCalled()
  })

  it("suppresses pending errors after permission revocation", async () => {
    let reject!: (reason: Error) => void

    archive.mockReturnValueOnce(
      new Promise<Supplier>((_, fail) => { reject = fail }),
    )

    await openArchive()
    await confirm()

    state.grants = ["suppliers.read"]
    await render()

    await act(async () => reject(new Error("Network failure")))

    expect(confirmation()).toBeNull()
    expect(host.textContent).not.toContain(
      "Archiving could not be confirmed.",
    )
  })

  it("reports directory refresh failure", async () => {
    archive.mockResolvedValueOnce(archived)
    state.invalidate.mockRejectedValueOnce(
      new Error("Refresh failed"),
    )

    await openArchive()
    await confirm()

    expect(host.textContent).toContain(
      "Unable to refresh supplier records.",
    )
  })
})


describe("Archive refresh protection", () => {
  it("blocks another archive after refresh failure", async () => {
    archive.mockResolvedValueOnce(archived)
    state.invalidate.mockRejectedValueOnce(
      new Error("Refresh failed"),
    )

    await openArchive()
    await confirm()

    expect(state.invalidate).toHaveBeenCalledWith({
      queryKey: ["suppliers"],
    }, {
      throwOnError: true,
    })

    expect(archiveButton()?.disabled).toBe(true)
    expect(findButton("Reload Supplier Directory")).toBeDefined()

    await act(async () => archiveButton()?.click())

    expect(confirmation()).toBeNull()
    expect(archive).toHaveBeenCalledTimes(1)
  })

  it("keeps archive blocked when manual refresh fails", async () => {
    archive.mockResolvedValueOnce(archived)
    state.invalidate.mockRejectedValueOnce(
      new Error("Refresh failed"),
    )
    state.refetch.mockRejectedValueOnce(
      new Error("Still unavailable"),
    )

    await openArchive()
    await confirm()
    await click("Reload Supplier Directory")

    expect(archiveButton()?.disabled).toBe(true)
    expect(findButton("Reload Supplier Directory")).toBeDefined()
    expect(archive).toHaveBeenCalledTimes(1)
  })

  it("restores archive availability after verified reload", async () => {
    archive.mockRejectedValueOnce(new Error("Network failure"))
    state.invalidate.mockRejectedValueOnce(
      new Error("Refresh failed"),
    )

    await openArchive()
    await confirm()

    expect(archiveButton()?.disabled).toBe(true)

    await click("Reload Supplier Directory")

    expect(state.refetch).toHaveBeenCalledWith({
      throwOnError: true,
    })
    expect(archiveButton()?.disabled).toBe(false)
    expect(findButton("Reload Supplier Directory")).toBeUndefined()
  })

  it("rejects placeholder data during manual reload", async () => {
    archive.mockResolvedValueOnce(archived)
    state.invalidate.mockRejectedValueOnce(
      new Error("Refresh failed"),
    )

    state.refetch.mockResolvedValueOnce({
      isSuccess: true,
      isPlaceholderData: true,
      data: { items: [active] },
    })

    await openArchive()
    await confirm()
    await click("Reload Supplier Directory")

    expect(archiveButton()?.disabled).toBe(true)
    expect(findButton("Reload Supplier Directory")).toBeDefined()
  })

  it("disables all archive actions during a pending mutation", async () => {
    let finish!: (value: Supplier) => void

    state.records = [
      active,
      { ...active, id: "supplier-2", supplier_code: "SUP-000002", name: "Second Supplier" },
    ]

    archive.mockReturnValueOnce(
      new Promise(resolve => { finish = resolve })
    )

    await render()
    await openArchive()
    await confirm()

    const actions = host.querySelectorAll<HTMLButtonElement>(
      'button[aria-label^="Archive "]',
    )

    expect(actions.length).toBe(2)
    expect([...actions].every(action => action.disabled)).toBe(true)

    await act(async () => finish(archived))
  })

  it("blocks opening confirmation from placeholder records", async () => {
    state.placeholder = true
    await render()

    expect(archiveButton()?.disabled).toBe(true)

    await act(async () => archiveButton()?.click())

    expect(confirmation()).toBeNull()
    expect(archive).not.toHaveBeenCalled()
  })
})

describe("Live supplier archive permission protection", () => {
  it("blocks confirmation during live permission refresh", async () => {
    await openArchive()

    state.permissionFetching = true

    await confirm()

    expect(archive).not.toHaveBeenCalled()
  })

  it("blocks confirmation after live archive permission revocation", async () => {
    await openArchive()

    state.grants = ["suppliers.read"]

    await confirm()

    expect(archive).not.toHaveBeenCalled()
  })
})
