import { describe, expect, it } from "vitest"
import {
  buildOpeningStock,
} from "@/app/(app)/products/_lib/product-validation"

const validDraft = {
  enabled: true,
  quantity: "100.125",
  unitCost: "250.50",
}

const now = new Date("2026-12-16T20:30:00Z")

describe("Opening stock validation", () => {
  it("omits opening stock when disabled", () => {
    expect(buildOpeningStock({
      enabled: false,
      quantity: "",
      unitCost: "",
    }, "Asia/Karachi", now)).toBeUndefined()
  })

  it("preserves exact decimal strings and business date", () => {
    expect(buildOpeningStock(
      validDraft, "Asia/Karachi", now
    )).toEqual({
      quantity: "100.125",
      opening_unit_cost: "250.50",
      effective_date: "2026-12-17",
    })
  })

  it("accepts explicitly entered zero cost", () => {
    expect(buildOpeningStock({
      ...validDraft,
      unitCost: "0",
    }, "Asia/Karachi", now)?.opening_unit_cost).toBe("0")
  })

  it.each([
    "", "0", "-1", "0.0001", "1e3",
    "100000000000", "NaN",
  ])("rejects invalid opening quantity %s", quantity => {
    expect(() => buildOpeningStock({
      ...validDraft,
      quantity,
    }, "Asia/Karachi", now)).toThrow("Opening quantity")
  })

  it.each([
    "", "-1", "1.001", "Infinity",
    "10000000000", "1e3",
  ])("rejects invalid opening cost %s", unitCost => {
    expect(() => buildOpeningStock({
      ...validDraft,
      unitCost,
    }, "Asia/Karachi", now)).toThrow("opening unit cost")
  })

  it("rejects an invalid business timezone", () => {
    expect(() => buildOpeningStock(
      validDraft, "Invalid/Timezone", now
    )).toThrow()
  })
})
