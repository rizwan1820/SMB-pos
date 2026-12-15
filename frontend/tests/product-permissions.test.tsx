import { act } from "react"
import { createRoot } from "react-dom/client"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import ProductsPage from "@/app/(app)/products/page"

let grants: string[] = []
let fetching = false
let success = true
const product = { id: "synthetic", name: "Synthetic", sku: "SKU-000001", barcode: "", category_id: "category", cost_price: "1", selling_price: "2", tax_rate: "0", low_stock_threshold: 0, status: "active" }
vi.mock("@tanstack/react-query", () => ({
  useQueryClient: () => ({ invalidateQueries: vi.fn() }),
  useQuery: ({ queryKey }: { queryKey: string[] }) => queryKey[0] === "products" ? {
    data: { items: [product], total: 1, permissions: grants }, isSuccess: success, isFetching: fetching, isLoading: false, isError: !success,
  } : { data: queryKey[0] === "categories" ? [] : {}, isSuccess: true, isFetching: false },
}))
vi.mock("@/components/workspace-identity", () => ({ useWorkspaceIdentity: () => ({ id: "actor", business_id: "tenant", role_id: "role", currency: "PKR" }) }))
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
