import {
  clearRegistrationRecovery,
} from "@/app/(app)/suppliers/_lib/supplier-registration-recovery"

import { act } from "react"
import { createRoot, type Root } from "react-dom/client"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import SuppliersPage from "@/app/(app)/suppliers/page"
import {
  createSupplier,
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
  invalidate: vi.fn(),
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
        items: [],
        total: 0,
        limit: 25,
        offset: 0,
      },
      isSuccess: true,
      isFetching: false,
      isLoading: false,
      isError: false,
      isPlaceholderData: false,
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
  clearRegistrationRecovery()
  vi.resetAllMocks()

  state.grants = ["suppliers.read", "suppliers.create"]
  state.permissionFetching = false
  state.permissionError = false
  state.generation = 0
  state.actor = "actor-1"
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

describe("Supplier registration recovery", () => {
  it("hides registration without create permission", async () => {
    state.grants = ["suppliers.read"]
    await render()

    expect(findButton("Add Supplier")).toBeUndefined()
    expect(create).not.toHaveBeenCalled()
  })

  it("supports registration with create-only permission", async () => {
    state.grants = ["suppliers.create"]
    await render()

    create.mockResolvedValueOnce(result)

    await openRegistration()
    await click("Create Supplier")

    expect(create).toHaveBeenCalledTimes(1)
    expect(host.textContent).toContain(
      "Supplier registered successfully. Code: SUP-000001.",
    )
  })

  it("displays successful registration", async () => {
    create.mockResolvedValueOnce(result)

    await openRegistration()
    await click("Create Supplier")

    expect(create).toHaveBeenCalledTimes(1)
    expect(host.textContent).toContain(
      "Supplier registered successfully. Code: SUP-000001.",
    )
    expect(findButton("Create Supplier")).toBeUndefined()
    expect(state.invalidate).toHaveBeenCalledWith({
      queryKey: ["suppliers"],
    })
  })

  it("displays duplicate warning without treating registration as failed", async () => {
    create.mockResolvedValueOnce({
      ...result,
      warnings: [{
        code: "duplicate_name",
        message: "A supplier with this name already exists.",
      }],
    })

    await openRegistration()
    await click("Create Supplier")

    expect(host.textContent).toContain(
      "Supplier registered successfully. Code: SUP-000001.",
    )
    expect(host.textContent).toContain(
      "a supplier with this name already exists",
    )
    expect(findButton("Retry Original Registration")).toBeUndefined()
  })

  it("blocks new registrations after an uncertain response", async () => {
    await uncertainRegistration()

    expect(button("Add Supplier").disabled).toBe(true)
    expect(button("Retry Original Registration").disabled).toBe(false)
    expect(findButton("Create Supplier")).toBeUndefined()
  })

  it("retries the original request with the same body and key", async () => {
    await uncertainRegistration()

    create.mockResolvedValueOnce(result)

    await click("Retry Original Registration")

    expect(create).toHaveBeenCalledTimes(2)
    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
    expect(button("Add Supplier").disabled).toBe(false)
  })

  it("allows correction after an initial validation rejection", async () => {
    create.mockRejectedValueOnce(
      new SupplierRequestError(422, "Invalid supplier details."),
    )

    await openRegistration()
    await click("Create Supplier")

    expect(document.body.textContent).toContain(
      "Invalid supplier details.",
    )

    create.mockResolvedValueOnce(result)

    await enterName("Corrected Supplier")
    await click("Create Supplier")

    expect(create).toHaveBeenCalledTimes(2)
    expect(create.mock.calls[0][1]).not.toBe(
      create.mock.calls[1][1],
    )
  })

  it("retains an uncertain request after a later validation rejection", async () => {
    await uncertainRegistration()

    create.mockRejectedValueOnce(
      new SupplierRequestError(422, "Invalid supplier details."),
    )

    await click("Retry Original Registration")

    expect(button("Add Supplier").disabled).toBe(true)
    expect(button("Retry Original Registration").disabled).toBe(false)
    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
  })

  it("clears unsent drafts when create permission is revoked", async () => {
    await openRegistration("Old Draft")

    state.grants = ["suppliers.read"]
    await render()

    expect(findButton("Create Supplier")).toBeUndefined()

    state.grants.push("suppliers.create")
    await render()

    expect(findButton("Create Supplier")).toBeUndefined()

    await click("Add Supplier")

    expect(
      document.querySelector<HTMLInputElement>(
        "#supplier-name",
      )?.value,
    ).toBe("")
  })

  it("preserves recovery when create permission is restored", async () => {
    await uncertainRegistration()

    state.grants = ["suppliers.read"]
    await render()

    expect(findButton("Retry Original Registration")).toBeUndefined()

    state.grants.push("suppliers.create")
    await render()

    expect(button("Retry Original Registration").disabled).toBe(false)

    create.mockResolvedValueOnce(result)
    await click("Retry Original Registration")

    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
  })

  it("blocks submission of a hidden category selection", async () => {
    await openRegistration()
    await click("Supplier category")

    state.grants = ["suppliers.create"]
    await render()

    expect(button("Create Supplier").disabled).toBe(true)

    await click("Create Supplier")

    expect(create).not.toHaveBeenCalled()
  })

  it("blocks category-containing recovery without read permission", async () => {
    create.mockRejectedValueOnce(new Error("Network failure"))

    await openRegistration()
    await click("Supplier category")
    await click("Create Supplier")

    state.grants = ["suppliers.create"]
    await render()

    expect(button("Retry Original Registration").disabled).toBe(true)
    expect(create).toHaveBeenCalledTimes(1)
  })

  it("does not replay an uncertain request in a new session", async () => {
    await uncertainRegistration()

    state.generation += 1
    await render()

    expect(findButton("Retry Original Registration")).toBeUndefined()
    expect(button("Add Supplier").disabled).toBe(false)
    expect(create).toHaveBeenCalledTimes(1)
  })

  it("does not replay an uncertain request for a different actor", async () => {
    await uncertainRegistration()

    state.actor = "actor-2"
    await render()

    expect(findButton("Retry Original Registration")).toBeUndefined()
    expect(create).toHaveBeenCalledTimes(1)
  })

  it("blocks duplicate submission while registration is pending", async () => {
    let resolve!: (value: SupplierRegistrationResult) => void

    create.mockReturnValueOnce(
      new Promise<SupplierRegistrationResult>(
        done => { resolve = done },
      ),
    )

    await openRegistration()

    const submitButton = button("Create Supplier")

    await act(async () => {
      submitButton.click()
      submitButton.click()
    })

    expect(create).toHaveBeenCalledTimes(1)

    await act(async () => resolve(result))
  })

  it.each([
    undefined,
    "",
    "INVALID",
    "SUP-123",
    "sup-000001",
    "SUP-000001A",
  ])("retains recovery for invalid supplier code %s", async code => {
    create.mockResolvedValueOnce({
      ...result,
      supplier_code: code,
    } as SupplierRegistrationResult)

    await openRegistration()
    await click("Create Supplier")

    expect(button("Add Supplier").disabled).toBe(true)
    expect(button("Retry Original Registration").disabled).toBe(false)
    expect(host.textContent).not.toContain(
      "Supplier registered successfully.",
    )

    create.mockResolvedValueOnce(result)
    await click("Retry Original Registration")

    expect(create).toHaveBeenCalledTimes(2)
    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
    expect(button("Add Supplier").disabled).toBe(false)
    expect(host.textContent).toContain("Code: SUP-000001.")
  })

  it("retains recovery when a successful response is malformed", async () => {
    create.mockResolvedValueOnce({
      ...result,
      id: "",
    })

    await openRegistration()
    await click("Create Supplier")

    expect(button("Retry Original Registration").disabled).toBe(false)
    expect(button("Add Supplier").disabled).toBe(true)
  })
})

async function remountDirectory() {
  await act(async () => root.unmount())
  root = createRoot(host)
  await render()
}

describe("Supplier navigation recovery", () => {
  it("preserves the original request across navigation", async () => {
    await uncertainRegistration()

    const original = create.mock.calls[0]

    await remountDirectory()

    expect(button("Add Supplier").disabled).toBe(true)

    create.mockResolvedValueOnce(result)

    await click("Retry Original Registration")

    expect(create).toHaveBeenCalledTimes(2)
    expect(create.mock.calls[1]).toEqual(original)
    expect(button("Add Supplier").disabled).toBe(false)
  })

  it("blocks new registration after remount while a request is pending", async () => {
    let resolve!: (value: SupplierRegistrationResult) => void

    create.mockReturnValueOnce(
      new Promise<SupplierRegistrationResult>(
        done => { resolve = done },
      ),
    )

    await openRegistration()
    await click("Create Supplier")

    await remountDirectory()

    expect(button("Add Supplier").disabled).toBe(true)
    expect(create).toHaveBeenCalledTimes(1)

    await act(async () => resolve(result))

    expect(button("Add Supplier").disabled).toBe(false)
    expect(create).toHaveBeenCalledTimes(1)
  })

  it("preserves a pending request that fails after navigation", async () => {
    let reject!: (reason: Error) => void

    create.mockReturnValueOnce(
      new Promise<SupplierRegistrationResult>(
        (_, fail) => { reject = fail },
      ),
    )

    await openRegistration()
    await click("Create Supplier")

    const original = create.mock.calls[0]

    await remountDirectory()

    await act(async () =>
      reject(new Error("Network failure")),
    )

    expect(button("Add Supplier").disabled).toBe(true)

    create.mockResolvedValueOnce(result)

    await click("Retry Original Registration")

    expect(create.mock.calls[1]).toEqual(original)
    expect(button("Add Supplier").disabled).toBe(false)
  })

  it("does not restore recovery after session retirement", async () => {
    await uncertainRegistration()

    state.generation += 1

    await remountDirectory()

    expect(button("Add Supplier").disabled).toBe(false)
    expect(create).toHaveBeenCalledTimes(1)
  })
})

describe("Live registration permission protection", () => {
  it("blocks submission when permission refresh starts before rendering", async () => {
    await openRegistration("Preserved Supplier")

    const submit = button("Create Supplier")
    expect(submit.disabled).toBe(false)

    state.permissionFetching = true

    await act(async () => submit.click())

    expect(create).not.toHaveBeenCalled()
    expect(
      document.querySelector<HTMLInputElement>("#supplier-name")?.value,
    ).toBe("Preserved Supplier")

    state.permissionFetching = false
    await render()

    create.mockResolvedValueOnce(result)
    await click("Create Supplier")

    expect(create).toHaveBeenCalledTimes(1)
  })

  it("blocks submission when create permission is revoked before rendering", async () => {
    await openRegistration()

    state.grants = ["suppliers.read"]

    await click("Create Supplier")

    expect(create).not.toHaveBeenCalled()
  })

  it("blocks category-assigned registration after live read permission loss", async () => {
    await openRegistration()
    await click("Supplier category")

    state.grants = ["suppliers.create"]

    await click("Create Supplier")

    expect(create).not.toHaveBeenCalled()
  })

  it("blocks recovery retry during live permission refresh", async () => {
    await uncertainRegistration()

    state.permissionFetching = true

    await click("Retry Original Registration")

    expect(create).toHaveBeenCalledTimes(1)

    state.permissionFetching = false
    await render()

    create.mockResolvedValueOnce(result)
    await click("Retry Original Registration")

    expect(create).toHaveBeenCalledTimes(2)
    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
  })
})
