import { describe, expect, it } from "vitest"
import { formatMoney } from "../lib/currency"

describe("formatMoney", () => {
  it("formats Pakistani rupees", () => {
    expect(formatMoney(25000, "PKR")).toBe("Rs. 25,000.00")
  })

  it("formats USD without relabeling", () => {
    expect(formatMoney(25000, "USD")).toBe("$25,000.00")
  })

  it("formats zero amounts", () => {
    expect(formatMoney(0, "PKR")).toBe("Rs. 0.00")
  })

  it("formats negative amounts", () => {
    expect(formatMoney(-1500, "PKR")).toBe("-Rs. 1,500.00")
  })

  it("accepts numeric API strings", () => {
    expect(formatMoney("1250.50", "PKR")).toBe("Rs. 1,250.50")
  })

  it("handles invalid amounts", () => {
    expect(formatMoney(NaN, "PKR")).toBe("\u2014")
  })

  it("rejects blank amounts without treating them as zero", () => {
    expect(formatMoney("", "PKR")).toBe("\u2014")
    expect(formatMoney("   ", "PKR")).toBe("\u2014")
    expect(formatMoney("0", "PKR")).toBe("Rs. 0.00")
  })

  it("does not assume a missing currency", () => {
    expect(formatMoney(100, "")).toBe("\u2014")
  })

  it("preserves other business currencies", () => {
    expect(formatMoney(100, "EUR")).toBe("\u20AC100.00")
  })
})
