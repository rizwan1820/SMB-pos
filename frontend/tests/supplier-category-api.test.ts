import { describe, expect, it } from "vitest"
import {
  prepareSupplierCategoryCreation,
  prepareSupplierCategoryUpdate,
  archiveSupplierCategory,
} from "../app/(app)/suppliers/_lib/supplier-api"
import type { SupplierCategory } from "../app/(app)/suppliers/_lib/supplier-types"

const category: SupplierCategory = {
  id: "category-1",
  name: "Electrical",
  status: "active",
  version: 4,
  created_at: "2026-12-17T00:00:00Z",
  updated_at: "2026-12-17T00:00:00Z",
}

describe("Supplier category creation contract", () => {
  it("trims category names", () => {
    expect(JSON.parse(
      prepareSupplierCategoryCreation("  Electrical  ")
    )).toEqual({ name: "Electrical" })
  })

  it("rejects blank names", () => {
    expect(() =>
      prepareSupplierCategoryCreation("   ")
    ).toThrow()
  })

  it("accepts the maximum name length", () => {
    expect(JSON.parse(
      prepareSupplierCategoryCreation("a".repeat(100))
    ).name).toHaveLength(100)
  })

  it("rejects oversized names", () => {
    expect(() =>
      prepareSupplierCategoryCreation("a".repeat(101))
    ).toThrow()
  })
})

describe("Supplier category update contract", () => {
  it("preserves the original version", () => {
    expect(
      prepareSupplierCategoryUpdate(category, "Sanitary")
    ).toEqual({ name: "Sanitary", version: 4 })
  })

  it("sends only the version for unchanged names", () => {
    expect(
      prepareSupplierCategoryUpdate(category, "Electrical")
    ).toEqual({ version: 4 })
  })

  it("normalizes whitespace before comparison", () => {
    expect(
      prepareSupplierCategoryUpdate(category, " Electrical ")
    ).toEqual({ version: 4 })
  })

  it("rejects blank update names", () => {
    expect(() =>
      prepareSupplierCategoryUpdate(category, " ")
    ).toThrow()
  })

  it("rejects oversized update names", () => {
    expect(() =>
      prepareSupplierCategoryUpdate(category, "a".repeat(101))
    ).toThrow()
  })

  it.each([0, -1, 1.5, NaN, Infinity, 2147483648])(
    "rejects invalid version %s",
    (version) => {
      expect(() =>
        prepareSupplierCategoryUpdate(
          { ...category, version },
          "Sanitary"
        )
      ).toThrow()
    }
  )

  it("rejects archived category updates", () => {
    expect(() =>
      prepareSupplierCategoryUpdate(
        { ...category, status: "archived" },
        "Sanitary"
      )
    ).toThrow()
  })

  it("rejects repeated archive requests locally", async () => {
    await expect(
      archiveSupplierCategory({
        ...category,
        status: "archived",
      })
    ).rejects.toThrow()
  })

  it("rejects invalid archive versions locally", async () => {
    await expect(
      archiveSupplierCategory({
        ...category,
        version: 0,
      })
    ).rejects.toThrow()
  })
})
