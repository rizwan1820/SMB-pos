import { act } from "react"
import { createRoot } from "react-dom/client"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { SupplierCategoryPicker } from "@/app/(app)/suppliers/_components/supplier-category-picker"

const state = vi.hoisted(() => ({
  enabled: false,
  lookupEnabled: false,
  lookupError: false,
  lookupFetching: false,
  hasNextPage: false,
  fetchNextPage: vi.fn(),
  refetch: vi.fn(),
}))

vi.mock("@/components/workspace-identity", () => ({
  useWorkspaceIdentity: () => ({
    id: "actor",
    business_id: "tenant",
    role_id: "role",
  }),
}))

vi.mock("@tanstack/react-query", () => ({
  useQuery: (options: {
    enabled: boolean
    queryKey: unknown[]
  }) => {
    state.lookupEnabled = options.enabled

    const id = options.queryKey[options.queryKey.length - 1]

    return {
      data: {
        id,
        name: id === "archived-1"
          ? "Old distributors"
          : "Historical category",
        status: id === "archived-1"
          ? "archived"
          : "active",
      },
      isFetching: state.lookupFetching,
      isError: state.lookupError,
      isSuccess: !state.lookupError,
    }
  },
  useInfiniteQuery: (options: { enabled: boolean }) => {
    state.enabled = options.enabled

    return {
      data: {
        pages: [{
          items: [
            { id: "active-1", name: "Manufacturers", status: "active" },
            { id: "archived-1", name: "Old distributors", status: "archived" },
          ],
          total: 2,
          limit: 25,
          offset: 0,
        }],
      },
      isFetching: false,
      isFetchingNextPage: false,
      isError: false,
      hasNextPage: state.hasNextPage,
      fetchNextPage: state.fetchNextPage,
      refetch: state.refetch,
    }
  },
}))

let host: HTMLDivElement
let root: ReturnType<typeof createRoot>

beforeEach(() => {
  vi.clearAllMocks()
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  state.enabled = false
  state.lookupEnabled = false
  state.lookupError = false
  state.lookupFetching = false
  state.hasNextPage = false
  host = document.createElement("div")
  document.body.append(host)
  root = createRoot(host)
})

afterEach(async () => {
  await act(async () => root.unmount())
  host.remove()
  vi.unstubAllGlobals()
})

function button(name: string) {
  const result = [...host.querySelectorAll("button")].find(
    item => item.getAttribute("aria-label") === name ||
      item.textContent?.trim() === name
  )
  if (!result) throw new Error(`Missing button: ${name}`)
  return result
}

async function click(name: string) {
  await act(async () => button(name).click())
}

async function setup(options: {
  activeOnly?: boolean
  disabled?: boolean
  value?: string
} = {}) {
  const onChange = vi.fn()

  await act(async () => root.render(
    <SupplierCategoryPicker
      label="Supplier category"
      value={options.value ?? ""}
      onChange={onChange}
      activeOnly={options.activeOnly ?? true}
      disabled={options.disabled ?? false}
    />
  ))

  return onChange
}

describe("Supplier category picker", () => {
  it("does not request a category when no value exists", async () => {
    await setup()
    expect(state.lookupEnabled).toBe(false)
  })

  it("resolves an existing category without opening the list", async () => {
    await setup({ value: "historical-1" })

    expect(state.lookupEnabled).toBe(true)
    expect(state.enabled).toBe(false)
    expect(button("Supplier category").textContent)
      .toContain("Historical category")
  })

  it("displays an existing archived category in active-only mode", async () => {
    await setup({ value: "archived-1" })

    expect(button("Supplier category").textContent)
      .toContain("Old distributors (archived)")
  })

  it("does not display cached category names after lookup failure", async () => {
    state.lookupError = true
    await setup({ value: "historical-1" })

    expect(button("Supplier category").textContent)
      .toContain("Category unavailable")
    expect(host.textContent).not.toContain("Historical category")
  })

  it("shows loading instead of unverified category information", async () => {
    state.lookupFetching = true
    await setup({ value: "historical-1" })

    expect(button("Supplier category").textContent)
      .toContain("Loading category...")
    expect(host.textContent).not.toContain("Historical category")
  })

  it("does not resolve category details when disabled", async () => {
    await setup({ value: "historical-1", disabled: true })

    expect(state.lookupEnabled).toBe(false)
    expect(host.textContent).not.toContain("Historical category")
  })

  it("loads categories only when opened", async () => {
    await setup()
    expect(state.enabled).toBe(false)

    await click("Supplier category")
    expect(state.enabled).toBe(true)
  })

  it("selects an active category", async () => {
    const onChange = await setup()
    await click("Supplier category")
    await click("Manufacturers")

    expect(onChange).toHaveBeenCalledWith("active-1")
    expect(state.enabled).toBe(false)
  })

  it("excludes archived categories in registration mode", async () => {
    await setup()
    await click("Supplier category")

    expect(host.textContent).toContain("Manufacturers")
    expect(host.textContent).not.toContain("Old distributors")
  })

  it("allows archived categories in directory filter mode", async () => {
    const onChange = await setup({ activeOnly: false })
    await click("Supplier category")
    await click("Old distributors (archived)")

    expect(onChange).toHaveBeenCalledWith("archived-1")
  })

  it("clears an existing category selection", async () => {
    const onChange = await setup({ value: "active-1" })
    await click("Clear supplier category")

    expect(onChange).toHaveBeenCalledWith("")
  })

  it("requests the next category page", async () => {
    state.hasNextPage = true
    await setup()
    await click("Supplier category")
    await click("Load more")

    expect(state.fetchNextPage).toHaveBeenCalledTimes(1)
  })

  it("prevents interaction when disabled", async () => {
    const onChange = await setup({ disabled: true })

    expect(button("Supplier category").disabled).toBe(true)
    expect(state.enabled).toBe(false)
    expect(onChange).not.toHaveBeenCalled()
  })
})
