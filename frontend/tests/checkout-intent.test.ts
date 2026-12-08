import { webcrypto } from "node:crypto"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { settleCheckout, hasPendingCheckout } from "../app/(app)/pos/_lib/checkout-intent"
import { getCheckoutReceipt, postCheckout, type CheckoutPayload } from "../app/(app)/pos/_lib/pos-api"

vi.mock("../app/(app)/pos/_lib/pos-api", async (original) => ({
  ...await original<typeof import("../app/(app)/pos/_lib/pos-api")>(),
  getCheckoutReceipt: vi.fn(), postCheckout: vi.fn(),
}))

const actor = { id: "operator", business_id: "tenant" }
const sale: CheckoutPayload = { customer_id: null, items: [{ product_id: "p", quantity: 1 }],
  payment_method: "cash", payment_reference: "private-reference", discount_amount: "0" }
const result = { order_id: "order", message: "ok", subtotal: "1.00", total_amount: "1.00",
  tax_amount: "0", discount_amount: "0", payment: { method: "cash", amount: "1.00", status: "completed" } }

beforeEach(() => {
  localStorage.clear()
  vi.stubGlobal("crypto", webcrypto)
  vi.stubGlobal("navigator", { locks: {
    request: (_name: string, _opt: unknown, callback: (lock: object) => unknown) => callback({}),
  } })
})
afterEach(() => { vi.unstubAllGlobals(); vi.resetAllMocks() })

it("retains a private operation key across an uncertain response and retries only the same sale", async () => {
  vi.mocked(postCheckout).mockRejectedValueOnce(new Error("network")).mockResolvedValueOnce(result)
  vi.mocked(getCheckoutReceipt).mockResolvedValue(null)
  await expect(settleCheckout(actor, sale)).rejects.toThrow("network")
  expect(localStorage.getItem(localStorage.key(0)!)).not.toContain("private-reference")
  expect(hasPendingCheckout({ ...actor, business_id: "other" })).toBe(false)
  await expect(settleCheckout(actor, { ...sale, discount_amount: "1" })).rejects.toThrow("original cart")
  await expect(settleCheckout(actor, sale)).resolves.toEqual({ result, matchesCart: true })
  expect(vi.mocked(postCheckout).mock.calls[0][1]).toEqual(vi.mocked(postCheckout).mock.calls[1][1])
  expect(hasPendingCheckout(actor)).toBe(false)
})

it("recovers a committed receipt without another POST or clearing a different cart", async () => {
  vi.mocked(postCheckout).mockRejectedValueOnce(new Error("lost"))
  await expect(settleCheckout(actor, sale)).rejects.toThrow()
  vi.mocked(getCheckoutReceipt).mockResolvedValue(result)
  await expect(settleCheckout(actor, { ...sale, items: [] }, true)).resolves.toEqual({ result, matchesCart: false })
  expect(postCheckout).toHaveBeenCalledTimes(1)
})
