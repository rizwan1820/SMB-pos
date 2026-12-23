import { beforeEach, afterEach, expect, it, vi } from "vitest"
import { sessionFetch } from "@/components/session-cache"
import { reactivateSupplier, SupplierRequestError } from "../app/(app)/suppliers/_lib/supplier-api"
import type { Supplier } from "../app/(app)/suppliers/_lib/supplier-types"
vi.mock("@/components/session-cache", () => ({ sessionFetch: vi.fn() }))
const original = { id: "synthetic", supplier_code: "SUP-000001", status: "archived", version: 2, category_id: "archived-category" } as Supplier
const confirmed = { ...original, status: "active", version: 3 }
beforeEach(() => { vi.resetAllMocks(); vi.stubEnv("NEXT_PUBLIC_API_URL", "http://localhost:8000") })
afterEach(() => vi.unstubAllEnvs())
it("sends only the archived version and verifies the original identity/category", async () => {
  vi.mocked(sessionFetch).mockResolvedValue(new Response(JSON.stringify(confirmed)))
  expect(await reactivateSupplier(original)).toEqual(confirmed)
  expect(sessionFetch).toHaveBeenCalledWith("http://localhost:8000/suppliers/synthetic/reactivate", expect.objectContaining({
    method: "PATCH", body: JSON.stringify({ version: 2 }), credentials: "include",
  }))
})
it.each([403, 404, 409])("preserves HTTP %s for safe UI handling", async status => {
  vi.mocked(sessionFetch).mockResolvedValue(new Response("{}", { status }))
  await expect(reactivateSupplier(original)).rejects.toMatchObject({ status, name: "SupplierRequestError" } satisfies Partial<SupplierRequestError>)
})
it.each([{}, { ...confirmed, id: "foreign" }, { ...confirmed, supplier_code: "SUP-000002" },
  { ...confirmed, version: 2 }, { ...confirmed, status: "archived" }, { ...confirmed, category_id: null }])("rejects unverified response %#", async body => {
  vi.mocked(sessionFetch).mockResolvedValue(new Response(JSON.stringify(body)))
  await expect(reactivateSupplier(original)).rejects.toThrow("could not be verified")
})
it.each([202, 204])("does not confirm HTTP %s", async status => {
  vi.mocked(sessionFetch).mockResolvedValue(new Response(status === 204 ? null : JSON.stringify(confirmed), { status }))
  await expect(reactivateSupplier(original)).rejects.toThrow("could not be verified")
})
it.each([0, 2147483647, 2.5])("rejects invalid/overflow version %s before dispatch", async version => {
  await expect(reactivateSupplier({ ...original, version })).rejects.toThrow()
  expect(sessionFetch).not.toHaveBeenCalled()
})

it("reactivates a historical inactive supplier", async () => {
  vi.mocked(sessionFetch).mockResolvedValue(
    new Response(JSON.stringify(confirmed))
  )
  expect(await reactivateSupplier({
    ...original, status: "inactive",
  })).toEqual(confirmed)
  expect(sessionFetch).toHaveBeenCalledTimes(1)
})

it("rejects an inactive response as successful reactivation", async () => {
  vi.mocked(sessionFetch).mockResolvedValue(
    new Response(JSON.stringify({ ...confirmed, status: "inactive" }))
  )
  await expect(reactivateSupplier({
    ...original, status: "inactive",
  })).rejects.toThrow("could not be verified")
})
