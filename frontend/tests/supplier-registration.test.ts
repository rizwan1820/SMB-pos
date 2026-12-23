import { describe, expect, it } from "vitest"
import {
  prepareSupplierRegistration,
  supplierToForm,
} from "../app/(app)/suppliers/_lib/supplier-api"
import {
  emptySupplierForm,
  type Supplier,
} from "../app/(app)/suppliers/_lib/supplier-types"

describe("Supplier registration payload", () => {
  it("supports name-only registration", () => {
    const payload = JSON.parse(
      prepareSupplierRegistration({
        ...emptySupplierForm,
        name: "Test Supplier",
      })
    )

    expect(payload.name).toBe("Test Supplier")
    expect(payload).not.toHaveProperty("supplier_code")
    expect(payload.contact_person).toBeNull()
    expect(payload.phone).toBeNull()
    expect(payload.email).toBeNull()
    expect(payload.address).toBeNull()
    expect(payload.category_id).toBeNull()
  })

  it("defaults new suppliers to Pakistan", () => {
    const payload = JSON.parse(
      prepareSupplierRegistration({
        ...emptySupplierForm,
        name: "Test Supplier",
      })
    )

    expect(payload.country).toBe("PK")
  })

  it("trims supplier information", () => {
    const payload = JSON.parse(
      prepareSupplierRegistration({
        ...emptySupplierForm,
        name: "  Test Supplier  ",
        city: "  Lahore  ",
        notes: "  Wholesale vendor  ",
      })
    )

    expect(payload.name).toBe("Test Supplier")
    expect(payload).not.toHaveProperty("supplier_code")
    expect(payload.city).toBe("Lahore")
    expect(payload.notes).toBe("Wholesale vendor")
  })

  it("preserves leading zeros in identifiers", () => {
    const payload = JSON.parse(
      prepareSupplierRegistration({
        ...emptySupplierForm,
        name: "Test Supplier",
        cnic: "0012345678901",
        ntn: "0012345",
        strn: "000123456",
      })
    )

    expect(payload.cnic).toBe("0012345678901")
    expect(payload.ntn).toBe("0012345")
    expect(payload.strn).toBe("000123456")
  })

  it("omits blank sensitive identifiers", () => {
    const payload = JSON.parse(
      prepareSupplierRegistration({
        ...emptySupplierForm,
        name: "Test Supplier",
        cnic: " ",
      })
    )

    expect(payload).not.toHaveProperty("cnic")
    expect(payload).not.toHaveProperty("ntn")
    expect(payload).not.toHaveProperty("strn")
  })

  it("does not submit supplier status", () => {
    const payload = JSON.parse(
      prepareSupplierRegistration({
        ...emptySupplierForm,
        name: "Test Supplier",
        status: "archived",
      })
    )

    expect(payload).not.toHaveProperty("status")
  })

  it("includes the selected category", () => {
    const categoryId = "12345678-1234-4234-8234-123456789012"

    const payload = JSON.parse(
      prepareSupplierRegistration({
        ...emptySupplierForm,
        name: "Test Supplier",
        category_id: categoryId,
      })
    )

    expect(payload.category_id).toBe(categoryId)
  })

  it("includes optional supplier information", () => {
    const payload = JSON.parse(
      prepareSupplierRegistration({
        ...emptySupplierForm,
        name: "Test Supplier",
        alternative_phone: "03001234567",
        province: "Punjab",
        postcode: "54000",
        payment_terms: "Net 30",
        tax_registration_status: "Registered",
      })
    )

    expect(payload.alternative_phone).toBe("03001234567")
    expect(payload.province).toBe("Punjab")
    expect(payload.postcode).toBe("54000")
    expect(payload.payment_terms).toBe("Net 30")
    expect(payload.tax_registration_status).toBe("Registered")
  })
})

describe("Existing supplier form conversion", () => {
  const supplier: Supplier = {
    id: "test-supplier",
    supplier_code: "SUP-000001",
    version: 1,
    name: "Existing Supplier",
    contact_person: null,
    phone: null,
    email: null,
    address: null,
    notes: null,
    status: "active",
    country: null,
    cnic_masked: "*********1234",
    ntn_masked: "***1234",
    strn_masked: "*****1234",
  }

  it("does not copy the permanent code into editable fields", () => {
    expect(supplierToForm(supplier)).not.toHaveProperty("supplier_code")
  })

  it("does not copy masked identifiers into editable fields", () => {
    const form = supplierToForm(supplier)

    expect(form.cnic).toBe("")
    expect(form.ntn).toBe("")
    expect(form.strn).toBe("")
  })

  it("preserves unknown historical country", () => {
    expect(supplierToForm(supplier).country).toBe("")
  })

  it("normalizes nullable fields for controlled inputs", () => {
    const form = supplierToForm(supplier)

    expect(form.contact_person).toBe("")
    expect(form.phone).toBe("")
    expect(form.email).toBe("")
    expect(form.address).toBe("")
    expect(form.notes).toBe("")
  })
})
