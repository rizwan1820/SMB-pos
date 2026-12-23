import { act } from "react"
import { createRoot } from "react-dom/client"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import ProductsPage from "@/app/(app)/products/page"
import NewProductPage from "@/app/(app)/products/new/page"
import {
  createProduct,
  updateProduct,
  createProductWithOpening,
} from "@/app/(app)/products/_lib/product-api"

vi.mock("@/app/(app)/products/_lib/product-api", async importOriginal => ({
  ...await importOriginal<typeof import("@/app/(app)/products/_lib/product-api")>(),
  createProduct: vi.fn(),
  updateProduct: vi.fn(),
  createProductWithOpening: vi.fn(),
}))


const navigation = vi.hoisted(() => ({ push: vi.fn() }))
vi.mock("next/navigation", () => ({
  useRouter: () => navigation,
}))

let grants: string[] = []
let fetching = false
let success = true
const product = { id: "synthetic", name: "Synthetic", sku: "SKU-000001", barcode: "", category_id: "category", cost_price: "1", selling_price: "2", tax_rate: "0", low_stock_threshold: 0, status: "active" }
vi.mock("@tanstack/react-query", () => ({
  useQueryClient: () => ({ invalidateQueries: vi.fn() }),
  useInfiniteQuery: () => ({
    data: { pages: [] },
    isFetching: false,
    isFetchingNextPage: false,
    isError: false,
    hasNextPage: false,
    fetchNextPage: vi.fn(),
  }),
  useQuery: ({ queryKey }: { queryKey: string[] }) => queryKey[0] === "products" ? {
    data: { items: [product], total: 1, permissions: grants }, isSuccess: success, isFetching: fetching, isLoading: false, isError: !success,
  } : { data: queryKey[0] === "categories" ? [] : {}, isSuccess: true, isFetching: false },
}))
vi.mock("@/components/workspace-identity", () => ({ useWorkspaceIdentity: () => ({ id: "actor", business_id: "tenant", role_id: "role", currency: "PKR", timezone: "Asia/Karachi" }) }))
vi.mock("@/app/(app)/products/_components/category-manager", () => ({ CategoryManager: () => null }))
let host: HTMLDivElement
let root: ReturnType<typeof createRoot>
beforeEach(() => {
  grants = []; fetching = false; success = true
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  host = document.createElement("div"); document.body.append(host); root = createRoot(host)
})
afterEach(async () => { await act(async () => root.unmount()); host.remove(); vi.unstubAllGlobals() })
async function render() { await act(async () => root.render(<ProductsPage />)) }
const add = () => [...host.querySelectorAll("button")].some(button => button.textContent?.includes("Add Product"))
const edit = () => [...host.querySelectorAll("button")].some(button => button.textContent?.includes("Edit") || button.getAttribute("aria-label")?.startsWith("Edit"))
it("hides both actions without grants", async () => { await render(); expect(add()).toBe(false); expect(edit()).toBe(false) })
it("shows create and update independently", async () => {
  grants = ["products.create"]; await render(); expect(add()).toBe(true); expect(edit()).toBe(false)
  grants = ["products.update"]; await render(); expect(add()).toBe(false); expect(edit()).toBe(true)
})
it("fails closed during permission loading and errors despite cached grants", async () => {
  grants = ["products.create", "products.update"]; fetching = true
  await render(); expect(add()).toBe(false); expect(edit()).toBe(false)
  fetching = false; success = false
  await render(); expect(add()).toBe(false); expect(edit()).toBe(false)
})
it("removes actions after permission revocation", async () => {
  grants = ["products.create", "products.update"]; await render(); expect(add()).toBe(true); expect(edit()).toBe(true)
  grants = []; await render(); expect(add()).toBe(false); expect(edit()).toBe(false)
})

it("hides archive without update permission and removes it during loading", async () => {
  const archive = () => host.querySelector('[aria-label="Archive Synthetic"]')
  grants = ["products.create"]; await render(); expect(archive()).toBeNull()
  grants = ["products.update"]; await render(); expect(archive()).not.toBeNull()
  fetching = true; await render(); expect(archive()).toBeNull()
})


it("navigates to the dedicated creation page", async () => {
  navigation.push.mockClear()
  grants = ["products.create"]
  await render()
  const button = [...host.querySelectorAll("button")].find(
    item => item.textContent?.includes("Add Product")
  )!
  await act(async () => button.click())
  expect(navigation.push).toHaveBeenCalledWith("/products/new")
})

it("denies direct creation route access without permission", async () => {
  grants = ["products.update"]
  await act(async () => root.render(<NewProductPage />))
  expect(host.querySelector("form")).toBeNull()
  expect(host.textContent).toContain("not permitted")
})

it("allows the creation route only with verified create permission", async () => {
  grants = ["products.create"]
  await act(async () => root.render(<NewProductPage />))
  expect(host.querySelector("form")).not.toBeNull()
  expect(host.querySelector("#name")).not.toBeNull()

  fetching = true
  await act(async () => root.render(<NewProductPage />))
  expect(host.querySelector("form")).toBeNull()

  fetching = false
  grants = []
  await act(async () => root.render(<NewProductPage />))
  expect(host.querySelector("form")).toBeNull()
})


 // D6.2.1 workflow regression

async function renderCreation() {
  grants = [
    "products.create",
    "products.update",
    "inventory.opening.post",
  ]
  navigation.push.mockClear()
  vi.mocked(createProduct).mockReset()
  vi.mocked(updateProduct).mockReset()
  vi.mocked(createProductWithOpening).mockReset()

  await act(async () => root.render(<NewProductPage />))
}

function field(id: string): HTMLInputElement {
  const element = host.querySelector<HTMLInputElement>(`#${id}`)
  if (!element) throw new Error(`Missing input: ${id}`)
  return element
}

async function enterValue(id: string, value: string) {
  const input = field(id)
  const setter = Object.getOwnPropertyDescriptor(
    HTMLInputElement.prototype, "value"
  )!.set!

  await act(async () => {
    setter.call(input, value)
    input.dispatchEvent(new Event("input", { bubbles: true }))
  })
}

async function enableOpeningStock() {
  const checkbox = host.querySelector<HTMLInputElement>(
    'input[type="checkbox"]'
  )
  if (!checkbox) throw new Error("Missing opening stock checkbox")
  await act(async () => checkbox.click())
}

async function submitIntent(intent: string) {
  const button = host.querySelector<HTMLButtonElement>(
    `button[name="intent"][value="${intent}"]`
  )
  if (!button) throw new Error(`Missing submit button: ${intent}`)
  expect(button.disabled).toBe(false)
  await act(async () => button.click())
}

it("defaults opening unit cost to purchase price, not retail price", async () => {
  await renderCreation()
  await enterValue("cost-price", "100.25")
  await enterValue("selling-price", "150.75")
  await enableOpeningStock()

  expect(field("opening-cost").value).toBe("100.25")

  await enterValue("cost-price", "110.50")
  expect(field("opening-cost").value).toBe("110.50")

  await enterValue("selling-price", "175")
  expect(field("opening-cost").value).toBe("110.50")
})

it("preserves manually overridden opening cost", async () => {
  await renderCreation()
  await enterValue("cost-price", "100")
  await enableOpeningStock()
  await enterValue("opening-cost", "80.50")
  await enterValue("cost-price", "120")

  expect(field("opening-cost").value).toBe("80.50")
})

it("preserves explicit zero as an opening cost override", async () => {
  await renderCreation()
  await enterValue("cost-price", "100")
  await enableOpeningStock()
  await enterValue("opening-cost", "0")
  await enterValue("cost-price", "125")

  expect(field("opening-cost").value).toBe("0")
})

it("Save & Edit creates once and updates the same product", async () => {
  await renderCreation()

  const created = {
    ...product,
    id: "d621-created-product",
    name: "D6.2.1 Synthetic",
    category_id: null,
    barcode: null,
    cost_price: "100",
    selling_price: "150",
  }

  vi.mocked(createProduct).mockResolvedValue(created)
  vi.mocked(updateProduct).mockResolvedValue({
    ...created,
    selling_price: "175",
  })

  await enterValue("name", created.name)
  await enterValue("cost-price", "100")
  await enterValue("selling-price", "150")
  await submitIntent("save-and-edit")

  expect(createProduct).toHaveBeenCalledTimes(1)
  expect(createProductWithOpening).not.toHaveBeenCalled()
  expect(navigation.push).not.toHaveBeenCalled()
  expect(host.textContent).toContain("Edit Product")
  expect(field("sku").value).toBe(created.sku)
  expect(host.querySelector("#opening-cost")).toBeNull()

  await enterValue("selling-price", "175")
  await submitIntent("save")

  expect(createProduct).toHaveBeenCalledTimes(1)
  expect(updateProduct).toHaveBeenCalledTimes(1)
  expect(updateProduct).toHaveBeenCalledWith(
    created.id,
    expect.objectContaining({ selling_price: "175" })
  )
  expect(navigation.push).toHaveBeenCalledWith("/products")
})


it("D6.2.3 duplicate submission creates only one product", async () => {
  await renderCreation()

  const created = {
    ...product,
    id: "d623-created-product",
    name: "D6.2.3 Synthetic",
  }

  let finish!: (value: typeof created) => void

  vi.mocked(createProduct).mockImplementation(
    () => new Promise(resolve => { finish = resolve })
  )

  await enterValue("name", created.name)
  await enterValue("cost-price", "100")
  await enterValue("selling-price", "150")

  const button = host.querySelector<HTMLButtonElement>(
    'button[name="intent"][value="save-and-edit"]'
  )
  if (!button) throw new Error("Missing Save & Edit button")

  await act(async () => {
    button.click()
    button.click()
    button.click()
  })

  expect(createProduct).toHaveBeenCalledTimes(1)

  await act(async () => finish(created))

  expect(createProduct).toHaveBeenCalledTimes(1)
  expect(updateProduct).not.toHaveBeenCalled()
})
