import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { sessionFetch } from "@/components/session-cache"
import { getSupplierProfile, supplierToForm, updateSupplier } from "../app/(app)/suppliers/_lib/supplier-api"
import type { Supplier } from "../app/(app)/suppliers/_lib/supplier-types"

vi.mock("@/components/session-cache", () => ({ sessionFetch: vi.fn() }))
const original: Supplier = {
  id: "supplier", business_id: "tenant", supplier_code: "SUP-000001",
  status: "active", version: 2, name: "Synthetic", category_id: null,
  contact_person: null, phone: null, alternative_phone: null, email: null,
  address: null, city: null, province: null, country: "PK", postcode: null,
  tax_registration_status: null, payment_terms: null, notes: null,
  cnic_masked: null, ntn_masked: "***2345", strn_masked: null,
  created_at: "2026-12-22T00:00:00Z", updated_at: "2026-12-22T00:00:00Z",
}
const form = { ...supplierToForm(original), name: "Changed" }
const confirmed = { ...original, name: "Changed", version: 3 }
beforeEach(() => { vi.resetAllMocks(); vi.stubEnv("NEXT_PUBLIC_API_URL", "http://localhost:8000") })
afterEach(() => vi.unstubAllEnvs())
function respond(body: unknown, status = 200) {
  vi.mocked(sessionFetch).mockResolvedValue(new Response(JSON.stringify(body), { status }))
}
it("confirms the exact changed update contract", async () => {
  respond(confirmed)
  expect(await updateSupplier(original, form)).toEqual(confirmed)
  expect(sessionFetch).toHaveBeenCalledTimes(1)
})
it("accepts unchanged version for a no-op", async () => {
  respond(original)
  expect(await updateSupplier(original, supplierToForm(original))).toEqual(original)
})
it.each([2, 3])("accepts masked identifier replacement/no-op at version %s", async version => {
  respond({ ...original, version })
  expect((await updateSupplier(original, { ...supplierToForm(original), ntn: "0012345" })).version).toBe(version)
})
it.each([
  {}, null, [], { ...confirmed, id: "foreign" }, { ...confirmed, business_id: "foreign" },
  { ...confirmed, supplier_code: "SUP-000002" }, { ...confirmed, status: "archived" },
  { ...confirmed, version: 2 }, { ...confirmed, version: 4 }, { ...confirmed, version: 3.5 },
  { ...confirmed, name: "Wrong" }, { ...confirmed, phone: 123 },
  { ...confirmed, created_at: undefined },
])("rejects malformed or mismatching confirmation %#", async body => {
  respond(body)
  await expect(updateSupplier(original, form)).rejects.toThrow("could not be verified")
})
it.each(["", "not-json"])("rejects invalid/empty JSON %s", async body => {
  vi.mocked(sessionFetch).mockResolvedValue(new Response(body))
  await expect(updateSupplier(original, form)).rejects.toThrow()
})
it("rejects HTTP 202 even with a matching result", async () => {
  respond(confirmed, 202)
  await expect(updateSupplier(original, form)).rejects.toThrow("could not be verified")
})
it("rejects an incremented no-op response", async () => {
  respond({ ...original, version: 3 })
  await expect(updateSupplier(original, supplierToForm(original))).rejects.toThrow()
})
it("does not retry a network failure", async () => {
  vi.mocked(sessionFetch).mockRejectedValue(new Error("Network unavailable"))
  await expect(updateSupplier(original, form)).rejects.toThrow()
  expect(sessionFetch).toHaveBeenCalledTimes(1)
})
it("requires exact 200 for recovery reads and bypasses browser caches", async () => {
  respond(original, 202)
  await expect(getSupplierProfile(original.id)).rejects.toThrow("could not be verified")
  expect(sessionFetch).toHaveBeenCalledWith(expect.any(String), expect.objectContaining({ cache: "no-store" }))
})
