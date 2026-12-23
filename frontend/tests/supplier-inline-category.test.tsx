import {
  clearCategoryRecovery,
} from "@/app/(app)/suppliers/_lib/supplier-category-recovery"

import { act, useState } from "react"
import { createRoot, type Root } from "react-dom/client"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { SupplierFormDialog } from "../app/(app)/suppliers/_components/supplier-form-dialog"
import {
  createSupplierCategory,
  getSupplierCategoryProfile,
} from "../app/(app)/suppliers/_lib/supplier-api"
import {
  emptySupplierForm,
  type SupplierCategory,
} from "../app/(app)/suppliers/_lib/supplier-types"

const session = vi.hoisted(() => ({ generation: 0 }))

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
  currentSessionGeneration: () => session.generation,
  assertCurrentSession: (expected: number) => {
    if (expected !== session.generation) {
      throw new DOMException("Session changed", "AbortError")
    }
  },
}))

vi.mock("../app/(app)/suppliers/_lib/supplier-api", async (importOriginal) => {
  const actual = await importOriginal<
    typeof import("../app/(app)/suppliers/_lib/supplier-api")
  >()

  return {
    ...actual,
    createSupplierCategory: vi.fn(),
    getSupplierCategoryProfile: vi.fn(),
  }
})

vi.mock(
  "../app/(app)/suppliers/_components/supplier-category-picker",
  () => ({
    SupplierCategoryPicker: ({ value }: { value: string }) => (
      <div data-testid="selected-category">{value}</div>
    ),
  }),
)

const create = vi.mocked(createSupplierCategory)
const profile = vi.mocked(getSupplierCategoryProfile)
const submit = vi.fn()
const close = vi.fn()

const category: SupplierCategory = {
  id: "category-1",
  name: "Electrical",
  status: "active",
  version: 1,
  created_at: "2026-12-17T00:00:00Z",
  updated_at: "2026-12-17T00:00:00Z",
}

let root: Root
let container: HTMLDivElement
let client: QueryClient

function Harness({
  allowed,
  readable,
  blocked,
}: {
  allowed: boolean
  readable: boolean
  blocked: boolean
}) {
  const [form, setForm] = useState({
    ...emptySupplierForm,
    name: "Test Supplier",
  })

  return (
    <SupplierFormDialog
      editingSupplier={null}
      canReadCategories={readable}
      canCreateCategories={allowed}
      submissionBlocked={blocked}
      form={form}
      formError={null}
      saving={false}
      onFormChange={setForm}
      onClose={close}
      onSubmit={() => { submit(form) }}
    />
  )
}

async function render(
  allowed = true,
  readable = true,
  blocked = false,
) {
  await act(async () => {
    root.render(
      <QueryClientProvider client={client}>
        <Harness
          allowed={allowed}
          readable={readable}
          blocked={blocked}
        />
      </QueryClientProvider>,
    )
  })
}

function button(label: string) {
  const result = Array.from(
    document.querySelectorAll<HTMLButtonElement>("button"),
  ).find(element => element.textContent?.trim() === label)

  if (!result) throw new Error(`Button not found: ${label}`)

  return result
}

async function click(label: string) {
  await act(async () => {
    button(label).click()
  })
}

async function enterCategory(name: string) {
  const input = document.querySelector<HTMLInputElement>(
    "#inline-category-name",
  )

  if (!input) throw new Error("Category input not found")

  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(
      HTMLInputElement.prototype,
      "value",
    )?.set

    setter?.call(input, name)
    input.dispatchEvent(new Event("input", { bubbles: true }))
  })
}

async function openCategory(name = "Electrical") {
  await click("New Category")
  await enterCategory(name)
}

async function unresolvedRequest() {
  create.mockRejectedValueOnce(new Error("Network failure"))

  await openCategory()
  await click("Create & Select")
}

beforeEach(async () => {
  clearCategoryRecovery()
  vi.resetAllMocks()
  session.generation = 0
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)

  container = document.createElement("div")
  document.body.appendChild(container)
  root = createRoot(container)

  client = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  })

  await render()
})

afterEach(async () => {
  await act(async () => root.unmount())
  client.clear()
  container.remove()
  vi.unstubAllGlobals()
})

describe("Inline supplier category creation", () => {
  it("keeps the native required input without a duplicate literal asterisk", () => {
    expect(document.querySelector('label[for="supplier-name"]')?.textContent).toBe("Supplier name")
    expect(document.querySelector<HTMLInputElement>("#supplier-name")?.required).toBe(true)
  })

  it("shows recovery guidance only after the initial category request is uncertain", async () => {
    let reject!: (reason: Error) => void
    create.mockReturnValueOnce(new Promise((_, fail) => { reject = fail }))
    await openCategory()
    await click("Create & Select")
    expect(document.body.textContent).not.toContain("Retry the original category request")
    await act(async () => reject(new Error("Network lost")))
    expect(document.body.textContent).toContain("Retry the original category request")
  })

  it("hides creation controls without category management permission", async () => {
    await render(false)

    expect(document.body.textContent).not.toContain("New Category")
    expect(button("Create Supplier").disabled).toBe(false)
    expect(create).not.toHaveBeenCalled()
  })

  it("hides category controls without read permission", async () => {
    await render(true, false)

    expect(document.body.textContent).not.toContain("New Category")
    expect(document.querySelector('[data-testid="selected-category"]')).toBeNull()
  })

  it("blocks supplier submission while the category panel is open", async () => {
    await openCategory()

    expect(button("Create Supplier").disabled).toBe(true)
    expect(submit).not.toHaveBeenCalled()
  })

  it("creates and verifies a category before selecting it", async () => {
    create.mockResolvedValueOnce(category)
    profile.mockResolvedValueOnce(category)

    await openCategory()
    await click("Create & Select")

    expect(create).toHaveBeenCalledTimes(1)
    expect(profile).toHaveBeenCalledWith(category.id)

    expect(
      document.querySelector('[data-testid="selected-category"]')?.textContent,
    ).toBe(category.id)

    expect(button("Create Supplier").disabled).toBe(false)
    expect(submit).not.toHaveBeenCalled()
  })

  it("does not select a category that became archived", async () => {
    create.mockResolvedValueOnce(category)
    profile.mockResolvedValueOnce({
      ...category,
      status: "archived",
    })

    await openCategory()
    await click("Create & Select")

    expect(
      document.querySelector('[data-testid="selected-category"]')?.textContent,
    ).toBe("")

    expect(document.body.textContent).toContain(
      "no longer available for selection",
    )
  })

  it("requires the original retry after an uncertain response", async () => {
    await unresolvedRequest()

    expect(button("Retry Original Request").disabled).toBe(false)
    expect(button("Create Supplier").disabled).toBe(true)

    const input = document.querySelector<HTMLInputElement>(
      "#inline-category-name",
    )

    expect(input?.disabled).toBe(true)
    expect(input?.value).toBe("Electrical")
  })

  it("allows supplier submission after category permission is revoked", async () => {
    await unresolvedRequest()
    await render(false)

    expect(document.body.textContent).not.toContain(
      "Retry Original Request",
    )

    expect(document.body.textContent).toContain(
      "Category creation access is currently unavailable",
    )

    expect(button("Create Supplier").disabled).toBe(false)

    await click("Create Supplier")

    expect(submit).toHaveBeenCalledTimes(1)
    expect(create).toHaveBeenCalledTimes(1)
  })

  it("allows dialog cancellation after category permission is revoked", async () => {
    await unresolvedRequest()
    await render(false)

    expect(button("Cancel").disabled).toBe(false)

    await click("Cancel")

    expect(close).toHaveBeenCalledTimes(1)
  })

  it("restores the original retry when permission returns", async () => {
    await unresolvedRequest()

    await render(false)
    await render(true)

    create.mockResolvedValueOnce(category)
    profile.mockResolvedValueOnce(category)

    await click("Retry Original Request")

    expect(create).toHaveBeenCalledTimes(2)
    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])

    expect(
      document.querySelector('[data-testid="selected-category"]')?.textContent,
    ).toBe(category.id)
  })

  it("preserves the independent supplier submission restriction", async () => {
    await unresolvedRequest()
    await render(false, false, true)

    expect(button("Create Supplier").disabled).toBe(true)
    expect(submit).not.toHaveBeenCalled()
  })

  it("does not select a pending category after permission is revoked", async () => {
    let resolve!: (value: SupplierCategory) => void

    create.mockReturnValueOnce(
      new Promise<SupplierCategory>(done => { resolve = done }),
    )

    await openCategory()
    await click("Create & Select")

    expect(button("Create Supplier").disabled).toBe(true)

    await render(false)

    await act(async () => {
      resolve(category)
    })

    expect(profile).not.toHaveBeenCalled()

    expect(
      document.querySelector('[data-testid="selected-category"]')?.textContent,
    ).toBe("")

    expect(button("Create Supplier").disabled).toBe(false)
  })
})
