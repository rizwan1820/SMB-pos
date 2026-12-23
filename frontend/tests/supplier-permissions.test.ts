import { describe, expect, it } from "vitest"
import {
  resolveSupplierPermissions,
} from "../app/(app)/suppliers/_lib/use-supplier-permissions"

const allGrants = [
  "suppliers.read",
  "suppliers.create",
  "suppliers.update",
  "suppliers.archive",
  "suppliers.reactivate",
  "suppliers.category.manage",
]

const denied = {
  canRead: false,
  canCreate: false,
  canUpdate: false,
  canArchive: false,
  canReactivate: false,
  canManageCategories: false,
}

describe("Supplier permission resolution", () => {
  it("denies every action without grants", () => {
    expect(resolveSupplierPermissions([], true)).toEqual(denied)
  })

  it("denies cached grants during unverified access", () => {
    expect(
      resolveSupplierPermissions(allGrants, false)
    ).toEqual(denied)
  })

  it("allows all explicitly granted permissions", () => {
    expect(
      resolveSupplierPermissions(allGrants, true)
    ).toEqual({
      canRead: true,
      canCreate: true,
      canUpdate: true,
      canArchive: true,
      canReactivate: true,
      canManageCategories: true,
    })
  })

  it("supports read-only employees", () => {
    expect(
      resolveSupplierPermissions(["suppliers.read"], true)
    ).toEqual({
      ...denied,
      canRead: true,
    })
  })

  it("supports create-only employees", () => {
    expect(
      resolveSupplierPermissions(["suppliers.create"], true)
    ).toEqual({
      ...denied,
      canCreate: true,
    })
  })

  it("does not grant archive through update permission", () => {
    expect(
      resolveSupplierPermissions(["suppliers.update"], true)
    ).toEqual({
      ...denied,
      canUpdate: true,
    })
  })

  it("does not grant update through archive permission", () => {
    expect(
      resolveSupplierPermissions(["suppliers.archive"], true)
    ).toEqual({
      ...denied,
      canArchive: true,
    })
  })

  it("keeps category management independent", () => {
    expect(
      resolveSupplierPermissions(
        ["suppliers.category.manage"], true
      )
    ).toEqual({
      ...denied,
      canManageCategories: true,
    })
  })

  it("rejects unrelated product permissions", () => {
    expect(
      resolveSupplierPermissions([
        "products.read",
        "products.create",
        "products.update",
      ], true)
    ).toEqual(denied)
  })

  it("rejects wildcard permissions", () => {
    expect(
      resolveSupplierPermissions(["*", "suppliers.*"], true)
    ).toEqual(denied)
  })

  it("rejects incorrectly named permissions", () => {
    expect(
      resolveSupplierPermissions([
        "supplier.read",
        "SUPPLIERS.CREATE",
        "suppliers.update ",
      ], true)
    ).toEqual(denied)
  })

  it("removes revoked permissions on subsequent resolution", () => {
    expect(
      resolveSupplierPermissions(allGrants, true).canUpdate
    ).toBe(true)

    expect(
      resolveSupplierPermissions(["suppliers.read"], true)
    ).toEqual({
      ...denied,
      canRead: true,
    })
  })
})
