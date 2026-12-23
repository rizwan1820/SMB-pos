import { describe, expect, it } from "vitest"
import {
  prepareSupplierUpdate,
  supplierToForm,
} from "../app/(app)/suppliers/_lib/supplier-api"
import type { Supplier } from "../app/(app)/suppliers/_lib/supplier-types"

const supplier: Supplier = {
  id: "supplier-1",
  supplier_code: "SUP-000001",
  name: "Test Supplier",
  version: 4,
  status: "active",
  contact_person: "Test Contact",
  phone: "03001234567",
  email: "supplier@example.com",
  address: null,
  notes: null,
  category_id: "category-1",
  country: "PK",
  cnic_masked: "*********1234",
  ntn_masked: "***5678",
  strn_masked: "******9012",
}

describe("Supplier partial updates", () => {
  it("never submits the permanent supplier code", () => {
    const form = {
      ...supplierToForm(supplier),
      name: "Updated Supplier",
      supplier_code: "SUP-999999",
    }

    expect(prepareSupplierUpdate(supplier, form)).toEqual({
      name: "Updated Supplier",
      version: 4,
    })
  })

  it("sends only the original version when unchanged", () => {
    expect(
      prepareSupplierUpdate(supplier, supplierToForm(supplier))
    ).toEqual({ version: 4 })
  })

  it("sends only the changed phone number", () => {
    const form = {
      ...supplierToForm(supplier),
      phone: "03009876543",
    }

    expect(prepareSupplierUpdate(supplier, form)).toEqual({
      phone: "03009876543",
      version: 4,
    })
  })

  it("allows intentional clearing of optional fields", () => {
    const form = {
      ...supplierToForm(supplier),
      email: "",
    }

    expect(prepareSupplierUpdate(supplier, form)).toEqual({
      email: null,
      version: 4,
    })
  })

  it("preserves existing sensitive identifiers when blank", () => {
    const form = {
      ...supplierToForm(supplier),
      cnic: " ",
      ntn: "",
      strn: "",
    }

    expect(prepareSupplierUpdate(supplier, form)).toEqual({
      version: 4,
    })
  })

  it("sends explicitly entered replacement identifiers", () => {
    const form = {
      ...supplierToForm(supplier),
      ntn: "0012345",
    }

    expect(prepareSupplierUpdate(supplier, form)).toEqual({
      ntn: "0012345",
      version: 4,
    })
  })

  it("never submits masked identifiers", () => {
    const payload = prepareSupplierUpdate(
      supplier,
      supplierToForm(supplier),
    )

    expect(JSON.stringify(payload)).not.toContain("*")
    expect(payload).not.toHaveProperty("cnic_masked")
    expect(payload).not.toHaveProperty("ntn_masked")
    expect(payload).not.toHaveProperty("strn_masked")
  })

  it("preserves an unchanged historical category", () => {
    expect(
      prepareSupplierUpdate(supplier, supplierToForm(supplier))
    ).not.toHaveProperty("category_id")
  })

  it("supports intentional category removal", () => {
    const form = {
      ...supplierToForm(supplier),
      category_id: "",
    }

    expect(prepareSupplierUpdate(supplier, form)).toEqual({
      category_id: null,
      version: 4,
    })
  })

  it("does not allow status changes through ordinary editing", () => {
    const form = {
      ...supplierToForm(supplier),
      status: "archived",
    }

    expect(prepareSupplierUpdate(supplier, form)).toEqual({
      version: 4,
    })
  })

  it("preserves unknown historical country values", () => {
    const original = { ...supplier, country: null }

    expect(
      prepareSupplierUpdate(original, supplierToForm(original))
    ).toEqual({ version: 4 })
  })

  it("ignores whitespace-only differences", () => {
    const form = {
      ...supplierToForm(supplier),
      name: "  Test Supplier  ",
    }

    expect(prepareSupplierUpdate(supplier, form)).toEqual({
      version: 4,
    })
  })
})
