import { act } from "react"
import { createRoot, type Root } from "react-dom/client"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { ReactivateSupplierAction } from "../app/(app)/suppliers/_components/reactivate-supplier-action"
import { SupplierRequestError } from "../app/(app)/suppliers/_lib/supplier-api"
import type { Supplier } from "../app/(app)/suppliers/_lib/supplier-types"

const state = vi.hoisted(() => ({ generation: 0, dispatch: true, mutate: vi.fn(), read: vi.fn(), invalidate: vi.fn() }))
vi.mock("@/components/session-cache", () => ({ currentSessionGeneration: () => state.generation }))
vi.mock("@tanstack/react-query", () => ({ useQueryClient: () => ({ invalidateQueries: state.invalidate }) }))
vi.mock("../app/(app)/suppliers/_lib/supplier-api", async original => ({
  ...await original<typeof import("../app/(app)/suppliers/_lib/supplier-api")>(),
  reactivateSupplier: state.mutate, getSupplierProfile: state.read,
}))
const supplier = { id: "supplier", name: "Synthetic", supplier_code: "SUP-000001", status: "archived", version: 2, category_id: "old-category" } as Supplier
let root: Root, container: HTMLDivElement
async function render(allowed = true, ready = true, record = supplier, scope = "actor:tenant:0") {
  await act(async () => root.render(<ReactivateSupplierAction supplier={record} scope={scope} allowed={allowed} ready={ready} canDispatch={() => state.dispatch} />))
}
function button(name: string) {
  return [...document.querySelectorAll<HTMLButtonElement>("button")].find(b => b.textContent === name)!
}
async function click(name: string) { await act(async () => button(name).click()) }
beforeEach(async () => {
  vi.clearAllMocks(); state.generation = 0; state.dispatch = true
  state.invalidate.mockResolvedValue(undefined)
  state.mutate.mockResolvedValue({ ...supplier, status: "active", version: 3 })
  state.read.mockResolvedValue(supplier)
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  container = document.createElement("div"); document.body.append(container); root = createRoot(container)
  await render()
})
afterEach(async () => { await act(async () => root.unmount()); container.remove(); vi.unstubAllGlobals() })

it("requires explicit confirmation and refreshes supplier caches", async () => {
  await click("Reactivate"); expect(state.mutate).not.toHaveBeenCalled()
  await click("Confirm reactivation")
  expect(state.mutate).toHaveBeenCalledExactlyOnceWith(supplier)
  expect(state.invalidate).toHaveBeenCalledWith({ queryKey: ["suppliers"] }, { throwOnError: true })
})
it("hides denied/active controls and disables unverified permissions", async () => {
  await render(false); expect(button("Reactivate")).toBeUndefined()
  await render(true, false); expect(button("Reactivate").disabled).toBe(true)
  await render(true, true, { ...supplier, status: "active" }); expect(button("Reactivate")).toBeUndefined()
})
it("blocks duplicate submissions", async () => {
  let resolve!: (value: Supplier) => void
  state.mutate.mockReturnValueOnce(new Promise(r => { resolve = r }))
  await click("Reactivate")
  await act(async () => { button("Confirm reactivation").click(); button("Confirm reactivation").click() })
  expect(state.mutate).toHaveBeenCalledTimes(1)
  await act(async () => resolve({ ...supplier, status: "active", version: 3 }))
})
it("refuses a changed version after confirmation opened", async () => {
  await click("Reactivate"); await render(true, true, { ...supplier, version: 4 })
  await click("Confirm reactivation"); expect(state.mutate).not.toHaveBeenCalled()
  expect(button("Reload supplier")).toBeDefined()
})
it.each([403, 404, 409, 500])("blocks retry after HTTP %s until explicit refresh", async status => {
  state.mutate.mockRejectedValueOnce(new SupplierRequestError(status, "Request denied"))
  await click("Reactivate"); await click("Confirm reactivation")
  expect(button("Reactivate")).toBeUndefined()
  await click("Reload supplier")
  expect(state.read).toHaveBeenCalledExactlyOnceWith(supplier.id)
  expect(state.mutate).toHaveBeenCalledTimes(1)
  expect(button("Reactivate")).toBeDefined()
})
it("does not claim success or automatically retry an uncertain write", async () => {
  state.mutate.mockRejectedValueOnce(new Error("network"))
  await click("Reactivate"); await click("Confirm reactivation")
  expect(document.body.textContent).toContain("Outcome could not be confirmed")
  expect(document.body.textContent).not.toContain("Supplier reactivated.")
  expect(state.mutate).toHaveBeenCalledTimes(1)
})
it.each(["session", "permission", "scope"])("retires delayed completion after %s change", async change => {
  let resolve!: (value: Supplier) => void
  state.mutate.mockReturnValueOnce(new Promise(r => { resolve = r }))
  await click("Reactivate"); await click("Confirm reactivation")
  if (change === "session") state.generation++
  if (change === "permission") { state.dispatch = false; await render(false) }
  if (change === "scope") await render(true, true, supplier, "another-tenant")
  await act(async () => resolve({ ...supplier, status: "active", version: 3 }))
  expect(state.invalidate).not.toHaveBeenCalled()
  expect(document.body.textContent).not.toContain("Supplier reactivated.")
})
it("keeps confirmed writes distinct from refresh failures", async () => {
  state.invalidate.mockRejectedValueOnce(new Error("refresh"))
  await click("Reactivate"); await click("Confirm reactivation")
  expect(document.body.textContent).toContain("Supplier reactivated, but refresh failed")
  expect(state.mutate).toHaveBeenCalledTimes(1)
})

it("requires confirmation for inactive supplier reactivation", async () => {
  const inactive = { ...supplier, status: "inactive" }
  await render(true, true, inactive)
  await click("Reactivate")
  expect(state.mutate).not.toHaveBeenCalled()
  await click("Confirm reactivation")
  expect(state.mutate).toHaveBeenCalledExactlyOnceWith(inactive)
})

it("hides inactive reactivation without permission", async () => {
  await render(false, true, { ...supplier, status: "inactive" })
  expect(button("Reactivate")).toBeUndefined()
  expect(state.mutate).not.toHaveBeenCalled()
})
