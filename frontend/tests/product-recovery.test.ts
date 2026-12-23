import { beforeEach, describe, expect, it } from "vitest"
import {
  productRecoveryScope,
  readProductRecovery,
  reserveProductRecovery,
  markProductUncertain,
  clearProductRecovery,
  isConfirmedProductRejection,
} from "@/app/(app)/products/_lib/product-recovery"
import { emptyProductForm } from "@/app/(app)/products/_lib/product-types"

const scope = productRecoveryScope({
  id: "actor-a",
  business_id: "tenant-a",
})

const recovery = {
  form: { ...emptyProductForm, name: "Synthetic product" },
  opening: {
    enabled: true,
    quantity: "10.125",
    unitCost: "250.50",
  },
  attempt: {
    key: "synthetic-key",
    body: '{"quantity":"10.125"}',
    date: "2026-12-16",
  },
  previouslyUncertain: false,
}

beforeEach(() => clearProductRecovery(scope))

describe("Product submission recovery", () => {
  it("preserves the exact original submission", () => {
    expect(reserveProductRecovery(scope, recovery)).toBe(true)
    expect(readProductRecovery(scope)).toEqual(recovery)
  })

  it("rejects a second submission in the same scope", () => {
    reserveProductRecovery(scope, recovery)
    expect(reserveProductRecovery(scope, {
      ...recovery,
      attempt: { ...recovery.attempt, key: "different" },
    })).toBe(false)

    expect(readProductRecovery(scope)?.attempt?.key)
      .toBe("synthetic-key")
  })

  it("retains the original key, body and date after uncertainty", () => {
    reserveProductRecovery(scope, recovery)
    markProductUncertain(scope)

    expect(readProductRecovery(scope)?.previouslyUncertain)
      .toBe(true)

    expect(readProductRecovery(scope)?.attempt)
      .toEqual(recovery.attempt)
  })

  it("isolates recovery between actors", () => {
    reserveProductRecovery(scope, recovery)

    expect(readProductRecovery(productRecoveryScope({
      id: "actor-b",
      business_id: "tenant-a",
    }))).toBeNull()
  })

  it("isolates recovery between businesses", () => {
    reserveProductRecovery(scope, recovery)

    expect(readProductRecovery(productRecoveryScope({
      id: "actor-a",
      business_id: "tenant-b",
    }))).toBeNull()
  })

  it("clears confirmed submissions", () => {
    reserveProductRecovery(scope, recovery)
    clearProductRecovery(scope)
    expect(readProductRecovery(scope)).toBeNull()
  })

  it("retains ordinary creation uncertainty without a retry key", () => {
    reserveProductRecovery(scope, {
      ...recovery,
      attempt: null,
    })

    markProductUncertain(scope)

    expect(readProductRecovery(scope)?.attempt).toBeNull()
    expect(readProductRecovery(scope)?.previouslyUncertain)
      .toBe(true)
  })

  it.each([400, 403, 404, 409, 422])(
    "recognizes initial rejection %s",
    status => {
      expect(isConfirmedProductRejection(status, false)).toBe(true)
    },
  )

  it.each([401, 408, 429, 500, 502, 503, 504])(
    "does not assume rejection %s means no commit",
    status => {
      expect(isConfirmedProductRejection(status, false)).toBe(false)
    },
  )

  it.each([400, 403, 404, 409, 422])(
    "does not clear an earlier uncertain submission on %s",
    status => {
      expect(isConfirmedProductRejection(status, true)).toBe(false)
    },
  )
})
