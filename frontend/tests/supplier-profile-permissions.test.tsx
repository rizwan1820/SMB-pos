import { act } from "react"
import { createRoot } from "react-dom/client"
import { afterEach, beforeEach, expect, it, vi } from "vitest"

import SupplierProfilePage from "@/app/(app)/suppliers/[supplierId]/page"
import { sessionFetch } from "@/components/session-cache"

import {
  updateSupplier,
  SupplierRequestError,
} from "@/app/(app)/suppliers/_lib/supplier-api"

import type {
  Supplier,
  SupplierProfile,
} from "@/app/(app)/suppliers/_lib/supplier-types"

const state = vi.hoisted(() => ({
  grants: [] as string[],
  fetching: false,
  error: false,
  generation: 0,
  retirementListeners: new Set<() => void>(),
  supplierId: "supplier-1",
  actor: "actor",
  tenant: "tenant",
  role: "role",
  refetch: vi.fn(),
  invalidate: vi.fn(),
  queries: [] as unknown[][],
}))

const supplier: SupplierProfile = {
  category_name: null,
  category_status: null,
  id: "supplier-1",
  supplier_code: "SUP-000001",
  name: "Synthetic Supplier",
  version: 4,
  status: "active",
  contact_person: null,
  phone: null,
  email: null,
  address: null,
  notes: null,
  category_id: null,
  country: "PK",
  business_id: "tenant",
  alternative_phone: null, city: null, province: null, postcode: null,
  tax_registration_status: null, payment_terms: null,
  cnic_masked: null, ntn_masked: null, strn_masked: null,
  created_at: "2026-12-22T00:00:00Z", updated_at: "2026-12-22T00:00:00Z",
}

let record = { ...supplier }

vi.mock("next/navigation", () => ({
  useParams: () => ({ supplierId: state.supplierId }),
}))

vi.mock("@/components/workspace-identity", () => ({
  useWorkspaceIdentity: () => ({
    id: state.actor,
    business_id: state.tenant,
    role_id: state.role,
  }),
}))

vi.mock("@/components/session-cache", () => ({
  subscribeSessionRetirement: (listener: () => void) => {
    state.retirementListeners.add(listener)
    return () => {
      state.retirementListeners.delete(listener)
    }
  },
  currentSessionGeneration: () => state.generation,
  assertCurrentSession: (generation: number) => {
    if (generation !== state.generation) {
      throw new Error("Session changed")
    }
  },
  sessionFetch: vi.fn(),
}))

vi.mock(
  "@/app/(app)/suppliers/_lib/supplier-api",
  async importOriginal => ({
    ...await importOriginal<
      typeof import("@/app/(app)/suppliers/_lib/supplier-api")
    >(),
    updateSupplier: vi.fn(),
  }),
)

vi.mock("@tanstack/react-query", () => ({
  useQueryClient: () => ({
    invalidateQueries: state.invalidate,
    getQueryState: (key: readonly unknown[]) => {
      const expected = [
        "workspace-permissions",
        state.actor,
        state.tenant,
        state.role,
      ]

      if (
        key.length !== expected.length ||
        !expected.every((value, index) => key[index] === value)
      ) {
        return undefined
      }

      return {
        data: state.grants,
        status: state.error ? "error" : "success",
        fetchStatus: state.fetching ? "fetching" : "idle",
      }
    },
  }),

  useQuery: ({ queryKey }: { queryKey: unknown[] }) => {
    state.queries.push(queryKey)
    if (queryKey[0] === "workspace-permissions") {
      return {
        data: state.grants,
        isSuccess: !state.error,
        isFetching: state.fetching,
        isPending: false,
        isError: state.error,
        fetchStatus: state.fetching ? "fetching" : "idle",
        refetch: vi.fn(),
      }
    }

    return {
      data: record,
      isSuccess: true,
      isFetching: false,
      isError: false,
      refetch: state.refetch,
    }
  },
}))

vi.mock(
  "@/app/(app)/suppliers/_components/supplier-category-picker",
  () => ({
    SupplierCategoryPicker: () => null,
  }),
)

let host: HTMLDivElement
let root: ReturnType<typeof createRoot>

beforeEach(() => {
  state.grants = ["suppliers.read", "suppliers.update"]
  state.queries = []
  state.fetching = false
  state.error = false
  state.generation = 0
  state.supplierId = "supplier-1"
  state.actor = "actor"
  state.tenant = "tenant"
  state.role = "role"
  record = { ...supplier }

  vi.clearAllMocks()
  state.refetch.mockResolvedValue({
    isSuccess: true,
    data: record,
  })
  state.invalidate.mockResolvedValue(undefined)
  vi.mocked(updateSupplier).mockResolvedValue(record)

  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  host = document.createElement("div")
  document.body.append(host)
  root = createRoot(host)
})

afterEach(async () => {
  await act(async () => root.unmount())
  host.remove()
  vi.unstubAllGlobals()
})

async function render() {
  await act(async () => root.render(<SupplierProfilePage />))
}

it.each(["active", "archived"] as const)("uses joined %s category without a category profile query", async status => {
  record = { ...supplier, category_id: "category-1", category_name: "Electrical", category_status: status }
  await render()
  expect(host.textContent).toContain(status === "archived" ? "Electrical (archived)" : "Electrical")
  expect(state.queries.some(key => key[0] === "suppliers" && key[1] === "profile")).toBe(true)
  expect(state.queries.some(key => key[0] === "supplier-categories")).toBe(false)
})

it("preserves unassigned and unavailable category labels", async () => {
  await render()
  expect(host.textContent).toContain("Uncategorized")
  record = { ...supplier, category_id: "unavailable" }
  await render()
  expect(host.textContent).toContain("Category unavailable")
  expect(state.queries.some(key => key[0] === "supplier-categories")).toBe(false)
})

function button(label: string) {
  return [...document.querySelectorAll<HTMLButtonElement>("button")]
    .find(item => item.textContent?.trim() === label)
}

function editForm() {
  return document.querySelector("#supplier-name")
}

async function openEdit() {
  const edit = button("Edit Supplier")
  expect(edit).toBeDefined()
  await act(async () => edit!.click())
  expect(editForm()).not.toBeNull()
}

it("displays the permanent supplier code without an editable code field", async () => {
  await render()

  expect(host.textContent).toContain(supplier.supplier_code)

  await openEdit()

  const editableValues = Array.from(
    document.querySelectorAll<HTMLInputElement>("input"),
  ).map(input => input.value)

  expect(editableValues).not.toContain(supplier.supplier_code)
})

it("denies direct profile access without read permission", async () => {
  state.grants = ["suppliers.update"]
  await render()

  expect(host.textContent).not.toContain(supplier.name)
  expect(host.textContent).not.toContain(supplier.supplier_code)
  expect(button("Edit Supplier")).toBeUndefined()
})

it("allows read-only access without editing", async () => {
  state.grants = ["suppliers.read"]
  await render()

  expect(host.textContent).toContain(supplier.name)
  expect(button("Edit Supplier")).toBeUndefined()
})

it("preserves verified profile data but blocks editing during permission refresh", async () => {
  await render()
  state.fetching = true
  await render()

  expect(host.textContent).toContain(supplier.name)
  expect(button("Edit Supplier")?.disabled).toBe(true)

  await act(async () => button("Edit Supplier")?.click())

  expect(state.refetch).not.toHaveBeenCalled()
  expect(editForm()).toBeNull()
  expect(updateSupplier).not.toHaveBeenCalled()

  state.fetching = false
  await render()

  expect(button("Edit Supplier")?.disabled).toBe(false)
})

it("hides cached profile data after permission failure", async () => {
  await render()
  state.error = true
  await render()

  expect(host.textContent).not.toContain(supplier.name)
  expect(host.textContent).not.toContain(supplier.supplier_code)
  expect(button("Edit Supplier")).toBeUndefined()
})

it("prevents editing archived suppliers", async () => {
  record = { ...supplier, status: "archived" }
  await render()

  expect(button("Edit Supplier")).toBeUndefined()
})

it("refreshes the supplier before opening an editing draft", async () => {
  await render()

  state.refetch.mockResolvedValue({
    isSuccess: true,
    data: { ...supplier, name: "Fresh Supplier", version: 5 },
  })

  await openEdit()

  expect(state.refetch).toHaveBeenCalledTimes(1)
  expect(
    document.querySelector<HTMLInputElement>("#supplier-name")?.value
  ).toBe("Fresh Supplier")
})

it("discards an editing draft after permission revocation", async () => {
  await render()
  await openEdit()

  state.grants = ["suppliers.read"]
  await render()

  expect(editForm()).toBeNull()

  state.grants = ["suppliers.read", "suppliers.update"]
  await render()

  expect(editForm()).toBeNull()
  expect(button("Edit Supplier")).toBeDefined()
})

it("discards an editing draft after permission verification failure", async () => {
  await render()
  await openEdit()

  state.error = true
  await render()
  expect(editForm()).toBeNull()

  state.error = false
  await render()
  expect(editForm()).toBeNull()
})

it("does not open a draft from a retired session response", async () => {
  let finish!: (value: {
    isSuccess: boolean
    data: Supplier
  }) => void

  state.refetch.mockImplementation(
    () => new Promise(resolve => { finish = resolve })
  )

  await render()
  await act(async () => button("Edit Supplier")!.click())

  state.generation++
  await act(async () => finish({
    isSuccess: true,
    data: supplier,
  }))

  expect(editForm()).toBeNull()
})

it("does not reopen a draft after permission loss during refresh", async () => {
  let finish!: (value: {
    isSuccess: boolean
    data: Supplier
  }) => void

  state.refetch.mockImplementation(
    () => new Promise(resolve => { finish = resolve })
  )

  await render()
  await act(async () => button("Edit Supplier")!.click())

  state.grants = ["suppliers.read"]
  await render()

  state.grants = ["suppliers.read", "suppliers.update"]
  await render()

  await act(async () => finish({
    isSuccess: true,
    data: supplier,
  }))

  expect(editForm()).toBeNull()
})

it("blocks repeated saves after a version conflict", async () => {
  vi.mocked(updateSupplier).mockRejectedValue(
    new SupplierRequestError(409, "Conflict")
  )

  await render()
  await openEdit()

  await act(async () => button("Save Changes")!.click())

  expect(updateSupplier).toHaveBeenCalledTimes(1)
  expect(button("Save Changes")?.disabled).toBe(true)
  expect(document.body.textContent).toContain(
    "The earlier save outcome may be unknown."
  )

  await act(async () => button("Save Changes")!.click())

  expect(updateSupplier).toHaveBeenCalledTimes(1)
})

it("closes the editing draft after a successful update", async () => {
  await render()
  await openEdit()

  await act(async () => button("Save Changes")!.click())

  expect(updateSupplier).toHaveBeenCalledTimes(1)
  expect(editForm()).toBeNull()
  expect(state.invalidate).toHaveBeenCalledWith({
    queryKey: ["suppliers"],
  }, {
    throwOnError: true,
  })
})


it.each(["actor", "tenant", "role"] as const)(
  "discards editing drafts after %s changes",
  async field => {
    await render()
    await openEdit()

    state[field] = "changed"
    await render()

    expect(editForm()).toBeNull()
    expect(updateSupplier).not.toHaveBeenCalled()
  },
)

it("rejects an outdated refresh after A-B-A navigation", async () => {
  let finish!: (value: {
    isSuccess: boolean
    data: Supplier
  }) => void

  state.refetch.mockImplementationOnce(
    () => new Promise(resolve => { finish = resolve })
  )

  await render()
  await act(async () => button("Edit Supplier")!.click())

  state.supplierId = "supplier-2"
  record = { ...supplier, id: "supplier-2", supplier_code: "SUP-000002" }
  await render()

  state.supplierId = "supplier-1"
  record = { ...supplier }
  await render()

  await act(async () => finish({
    isSuccess: true,
    data: supplier,
  }))

  expect(editForm()).toBeNull()
  expect(button("Edit Supplier")?.disabled).toBe(false)
})

it("allows a fresh edit after session retirement", async () => {
  let finish!: (value: {
    isSuccess: boolean
    data: Supplier
  }) => void

  state.refetch.mockImplementationOnce(
    () => new Promise(resolve => { finish = resolve })
  )

  await render()
  await act(async () => button("Edit Supplier")!.click())

  state.generation++
  await render()

  expect(button("Edit Supplier")?.disabled).toBe(false)

  await openEdit()

  await act(async () => finish({
    isSuccess: true,
    data: { ...supplier, name: "Retired response" },
  }))

  expect(
    document.querySelector<HTMLInputElement>("#supplier-name")?.value
  ).toBe(supplier.name)
})

it("suppresses stale refresh errors after identity changes", async () => {
  let fail!: (reason: Error) => void

  state.refetch.mockImplementationOnce(
    () => new Promise((_, reject) => { fail = reject })
  )

  await render()
  await act(async () => button("Edit Supplier")!.click())

  state.actor = "another-actor"
  await render()

  await act(async () => fail(new Error("Old request failed")))

  expect(editForm()).toBeNull()
  expect(host.textContent).not.toContain(
    "Unable to refresh supplier. Please try again."
  )
  expect(button("Edit Supplier")?.disabled).toBe(false)
})

it("distinguishes a successful update from refresh failure", async () => {
  state.invalidate.mockRejectedValueOnce(
    new Error("Refresh failed")
  )

  await render()
  await openEdit()

  await act(async () => button("Save Changes")!.click())

  expect(updateSupplier).toHaveBeenCalledTimes(1)
  expect(editForm()).toBeNull()
  expect(host.textContent).toContain(
    "Supplier unchanged, but the profile could not be refreshed."
  )
})

it("discards an existing draft after session retirement", async () => {
  await render()
  await openEdit()

  state.generation++
  await render()

  expect(editForm()).toBeNull()
  expect(button("Edit Supplier")?.disabled).toBe(false)
  expect(updateSupplier).not.toHaveBeenCalled()
})


it("immediately discards a draft on session retirement notification", async () => {
  await render()
  await openEdit()

  await act(async () => {
    state.generation++
    state.retirementListeners.forEach(listener => listener())
  })

  expect(editForm()).toBeNull()
  expect(button("Edit Supplier")?.disabled).toBe(false)
})

it("prevents an old save response from closing a newer draft", async () => {
  let finish!: (value: Supplier) => void

  vi.mocked(updateSupplier).mockImplementationOnce(
    () => new Promise(resolve => { finish = resolve })
  )

  await render()
  await openEdit()

  await act(async () => button("Save Changes")!.click())

  expect(updateSupplier).toHaveBeenCalledTimes(1)

  state.supplierId = "supplier-2"
  record = { ...supplier, id: "supplier-2", supplier_code: "SUP-000002", name: "Second Supplier" }

  state.refetch.mockResolvedValue({
    isSuccess: true,
    data: record,
  })

  await render()
  await openEdit()

  await act(async () => finish(supplier))

  expect(
    document.querySelector<HTMLInputElement>("#supplier-name")?.value
  ).toBe("Second Supplier")

  expect(button("Save Changes")?.disabled).toBe(false)
})

it("suppresses pending save errors after identity changes", async () => {
  let fail!: (reason: Error) => void

  vi.mocked(updateSupplier).mockImplementationOnce(
    () => new Promise((_, reject) => { fail = reject })
  )

  await render()
  await openEdit()
  await act(async () => button("Save Changes")!.click())

  state.actor = "another-actor"
  await render()
  await openEdit()

  await act(async () => fail(new Error("Retired save failure")))

  expect(editForm()).not.toBeNull()
  expect(document.body.textContent).not.toContain(
    "Retired save failure"
  )
  expect(button("Save Changes")?.disabled).toBe(false)
})

it("ignores a pending save response after session retirement", async () => {
  let finish!: (value: Supplier) => void

  vi.mocked(updateSupplier).mockImplementationOnce(
    () => new Promise(resolve => { finish = resolve })
  )

  await render()
  await openEdit()
  await act(async () => button("Save Changes")!.click())

  await act(async () => {
    state.generation++
    state.retirementListeners.forEach(listener => listener())
  })

  expect(editForm()).toBeNull()

  await openEdit()

  await act(async () => finish(supplier))

  expect(editForm()).not.toBeNull()
  expect(state.invalidate).not.toHaveBeenCalled()
  expect(button("Save Changes")?.disabled).toBe(false)
})

it("blocks an existing editing draft during live permission refresh", async () => {
  await render()
  await openEdit()

  state.fetching = true

  await act(async () => button("Save Changes")!.click())

  expect(updateSupplier).not.toHaveBeenCalled()
  expect(editForm()).not.toBeNull()

  state.fetching = false
  await render()

  await act(async () => button("Save Changes")!.click())

  expect(updateSupplier).toHaveBeenCalledTimes(1)
})

it("blocks saving after live update permission revocation", async () => {
  await render()
  await openEdit()

  state.grants = ["suppliers.read"]

  await act(async () => button("Save Changes")!.click())

  expect(updateSupplier).not.toHaveBeenCalled()
})

it("blocks opening an editing draft during live permission refresh", async () => {
  await render()

  state.fetching = true

  await act(async () => button("Edit Supplier")!.click())

  expect(state.refetch).not.toHaveBeenCalled()
  expect(editForm()).toBeNull()
})

it.each(["Network failure", "Supplier update response could not be verified."])(
  "retains the draft and verifies current state after %s", async message => {
    vi.mocked(updateSupplier).mockRejectedValueOnce(new Error(message))
    await render()
    await openEdit()
    await act(async () => button("Save Changes")!.click())
    expect(editForm()).not.toBeNull()
    expect(document.body.textContent).toContain("Current supplier verified: active, version 4")
    expect(button("Save Changes")?.disabled).toBe(true)
    expect(updateSupplier).toHaveBeenCalledTimes(1)
    expect(state.refetch).toHaveBeenCalledTimes(2)
    expect(state.invalidate).not.toHaveBeenCalled()
  },
)

it("retains an unconfirmed draft after failed recovery and retries only the read", async () => {
  vi.mocked(updateSupplier).mockRejectedValueOnce(new Error("Unconfirmed"))
  await render()
  await openEdit()
  state.refetch.mockRejectedValueOnce(new Error("Offline"))
  await act(async () => button("Save Changes")!.click())
  expect(editForm()).not.toBeNull()
  expect(document.body.textContent).toContain("Save outcome remains unconfirmed")
  await act(async () => button("Verify current supplier")!.click())
  expect(document.body.textContent).toContain("Current supplier verified")
  expect(updateSupplier).toHaveBeenCalledTimes(1)
})

it.each([{}, { ...supplier, id: "foreign" }, { ...supplier, supplier_code: "SUP-000002" },
  { ...supplier, version: 3 }])("rejects invalid recovery snapshot %#", async data => {
  vi.mocked(updateSupplier).mockRejectedValueOnce(new Error("Unconfirmed"))
  await render()
  await openEdit()
  state.refetch.mockResolvedValueOnce({ isSuccess: true, data })
  await act(async () => button("Save Changes")!.click())
  expect(document.body.textContent).toContain("Save outcome remains unconfirmed")
  expect(button("Save Changes")?.disabled).toBe(true)
  expect(editForm()).not.toBeNull()
})

it("ignores delayed recovery after session retirement", async () => {
  let finish!: (value: unknown) => void
  vi.mocked(updateSupplier).mockRejectedValueOnce(new Error("Unconfirmed"))
  await render()
  await openEdit()
  state.refetch.mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
  await act(async () => button("Save Changes")!.click())
  await act(async () => {
    state.generation++
    state.retirementListeners.forEach(listener => listener())
  })
  await openEdit()
  await act(async () => finish({ isSuccess: true, data: supplier }))
  expect(editForm()).not.toBeNull()
  expect(document.body.textContent).not.toContain("Current supplier verified")
  expect(state.invalidate).not.toHaveBeenCalled()
})

it.each([
  [200, {}], [202, supplier], [200, { ...supplier, id: "other" }],
  [200, { ...supplier, supplier_code: "SUP-000999" }],
  [200, { ...supplier, status: "archived" }], [200, { ...supplier, version: 8 }],
] as const)("retains drafts after real API confirmation rejection %#", async (status, body) => {
  const api = await vi.importActual<typeof import("@/app/(app)/suppliers/_lib/supplier-api")>(
    "@/app/(app)/suppliers/_lib/supplier-api")
  vi.stubEnv("NEXT_PUBLIC_API_URL", "http://localhost:8000")
  try {
    vi.mocked(updateSupplier).mockImplementationOnce(api.updateSupplier)
    vi.mocked(sessionFetch).mockResolvedValueOnce(new Response(JSON.stringify(body), { status }))
    await render()
    await openEdit()
    await act(async () => button("Save Changes")!.click())
    expect(editForm()).not.toBeNull()
    expect(button("Save Changes")?.disabled).toBe(true)
    expect(state.refetch).toHaveBeenCalledTimes(2)
    expect(state.invalidate).not.toHaveBeenCalled()
    expect(sessionFetch).toHaveBeenCalledTimes(1)
  } finally {
    vi.unstubAllEnvs()
  }
})
