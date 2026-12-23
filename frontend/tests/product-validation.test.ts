import { describe, expect, it } from "vitest"
import {
  validDecimal,
  validateProductPricing,
  businessToday,
} from "@/app/(app)/products/_lib/product-validation"
import { emptyProductForm } from "@/app/(app)/products/_lib/product-types"

describe("Exact product decimal validation", () => {
  it.each([
    "0", "0.00", "123.45", "9999999999.99",
  ])("accepts valid money %s", value => {
    expect(validDecimal(value, 10, 2)).toBe(true)
  })

  it.each([
    "-1", "1.001", "10000000000",
    "NaN", "Infinity", "1e3", "1,000", "",
  ])("rejects invalid money %s", value => {
    expect(validDecimal(value, 10, 2)).toBe(false)
  })

  it("accepts positive quantities with three decimal places", () => {
    expect(validDecimal("0.001", 11, 3, true)).toBe(true)
    expect(validDecimal("99999999999.999", 11, 3, true)).toBe(true)
  })

  it("rejects zero and excessive quantity precision", () => {
    expect(validDecimal("0.000", 11, 3, true)).toBe(false)
    expect(validDecimal("0.0001", 11, 3, true)).toBe(false)
  })

  it("allows name-only product creation with default prices", () => {
    expect(validateProductPricing({
      ...emptyProductForm, name: "Product",
    })).toBeNull()
  })

  it("allows optional wholesale price and explicit zero", () => {
    for (const wholesale_price of ["", "0", "120.50"]) {
      expect(validateProductPricing({
        ...emptyProductForm, wholesale_price,
      })).toBeNull()
    }
  })

  it("rejects invalid purchase price", () => {
    expect(validateProductPricing({
      ...emptyProductForm, cost_price: "-1",
    })).toContain("Purchase price")
  })

  it("rejects invalid wholesale precision", () => {
    expect(validateProductPricing({
      ...emptyProductForm, wholesale_price: "10.001",
    })).toContain("Wholesale price")
  })

  it("rejects invalid retail price", () => {
    expect(validateProductPricing({
      ...emptyProductForm, selling_price: "1e3",
    })).toContain("Retail price")
  })

  it("rejects tax rate exceeding schema precision", () => {
    expect(validateProductPricing({
      ...emptyProductForm, tax_rate: "1000",
    })).toContain("Tax rate")
  })

  it("rejects invalid stock threshold", () => {
    expect(validateProductPricing({
      ...emptyProductForm, low_stock_threshold: "1.0001",
    })).toContain("Low stock threshold")
  })
})

describe("Business effective date", () => {
  it("uses the business timezone across midnight", () => {
    const instant = new Date("2026-12-16T20:30:00Z")

    expect(businessToday("Asia/Karachi", instant)).toBe("2026-12-17")
    expect(businessToday("UTC", instant)).toBe("2026-12-16")
    expect(businessToday("America/Los_Angeles", instant)).toBe("2026-12-16")
  })

  it("rejects invalid timezone configuration", () => {
    expect(() => businessToday("Invalid/Timezone")).toThrow()
  })
})
