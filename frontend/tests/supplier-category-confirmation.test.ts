import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { sessionFetch } from "@/components/session-cache"
import { updateSupplierCategory, archiveSupplierCategory, createSupplierCategory, getSupplierCategoryProfile, createSupplier, archiveSupplier } from "../app/(app)/suppliers/_lib/supplier-api"
import type { SupplierCategory } from "../app/(app)/suppliers/_lib/supplier-types"
vi.mock("@/components/session-cache", () => ({ sessionFetch: vi.fn() }))
const fetcher = vi.mocked(sessionFetch)
const original: SupplierCategory = { id: "category-1", name: "Electrical", status: "active", version: 4,
  created_at: "2026-12-23T00:00:00Z", updated_at: "2026-12-23T00:00:00Z" }
const respond = (body: unknown, status = 200) => fetcher.mockResolvedValueOnce(new Response(JSON.stringify(body), { status }))
beforeEach(() => { fetcher.mockReset(); vi.stubEnv("NEXT_PUBLIC_API_URL", "https://synthetic.invalid") })
afterEach(() => vi.unstubAllEnvs())
it.each([{}, null, [], { ...original, id: "wrong", name: "Paint", version: 5 },
  { ...original, name: "wrong", version: 5 }, { ...original, name: "Paint", status: "archived", version: 5 },
  { ...original, name: "Paint", version: 4 }, { ...original, name: "Paint", version: 2147483648 },
  { ...original, name: "Paint", version: 5, created_at: "invalid" }])("rejects invalid update confirmation %j", async body => {
  respond(body); await expect(updateSupplierCategory(original, " Paint ")).rejects.toThrow()
})
it("requires exact 200, rejects malformed JSON and confirms real no-op", async () => {
  respond({ ...original, name: "Paint", version: 5 }, 202)
  await expect(updateSupplierCategory(original, "Paint")).rejects.toThrow()
  fetcher.mockResolvedValueOnce(new Response("not json", { status: 200 }))
  await expect(updateSupplierCategory(original, "Paint")).rejects.toThrow()
  respond(original)
  await expect(updateSupplierCategory(original, " Electrical ")).resolves.toEqual(original)
  respond({ ...original, name: "Paint", version: 5 })
  await expect(updateSupplierCategory(original, " Paint ")).resolves.toMatchObject({ version: 5 })
})
it.each([{}, { ...original, status: "archived" }, { ...original, status: "archived", version: 5, id: "wrong" },
  { ...original, status: "archived", version: 5, name: "wrong" }, { ...original, version: 5 }])("rejects invalid archive confirmation %j", async body => {
  respond(body); await expect(archiveSupplierCategory(original)).rejects.toThrow()
})
it("rejects 202 archive and accepts exact archived version", async () => {
  respond({ ...original, status: "archived", version: 5 }, 202)
  await expect(archiveSupplierCategory(original)).rejects.toThrow()
  respond({ ...original, status: "archived", version: 5 })
  await expect(archiveSupplierCategory(original)).resolves.toMatchObject({ status: "archived", version: 5 })
})
it.each([{}, { ...original, version: 1, name: "Wrong" }, { ...original, version: 2 },
  { ...original, version: 1, status: "archived" }])("rejects invalid category registration %j", async body => {
  respond(body, 201); await expect(createSupplierCategory('{"name":"Electrical"}', "key")).rejects.toThrow()
})
it("requires 201 category registration including durable replay", async () => {
  respond({ ...original, version: 1 }, 202)
  await expect(createSupplierCategory('{"name":"Electrical"}', "key")).rejects.toThrow()
  respond({ ...original, version: 1 }, 201)
  await expect(createSupplierCategory('{"name":"Electrical"}', "key")).resolves.toMatchObject({ version: 1 })
})
it("recovery validates identity and exact HTTP status without mutation", async () => {
  respond({ ...original, id: "wrong" }); await expect(getSupplierCategoryProfile(original.id)).rejects.toThrow()
  respond(original, 202); await expect(getSupplierCategoryProfile(original.id)).rejects.toThrow()
  respond(original); await expect(getSupplierCategoryProfile(original.id)).resolves.toEqual(original)
  expect(fetcher.mock.calls.every(([, init]) => !init?.method && init?.cache === "no-store")).toBe(true)
})
it.each([{}, { id: "supplier-1", supplier_code: "SUP-000001", status: "active", version: 2, warnings: [] },
  { id: "supplier-1", supplier_code: "SUP-000001", status: "active", version: 1, warnings: [null] }])("rejects invalid supplier registration %j", async body => {
  respond(body); await expect(createSupplier('{"name":"Supplier"}', "key")).rejects.toThrow()
})
it("rejects accepted-only supplier registration/archive", async () => {
  respond({ id: "s", supplier_code: "SUP-000001", status: "active", version: 1, warnings: [] }, 202)
  await expect(createSupplier('{"name":"Supplier"}', "key")).rejects.toThrow()
  respond({ id: "s", status: "archived", version: 2 }, 202)
  await expect(archiveSupplier("s", 1)).rejects.toThrow()
  respond({ id: "s", status: "archived", version: 2 })
  await expect(archiveSupplier("s", 1)).rejects.toThrow()
})
