export type SupplierProfile = Supplier & {
  category_name: string | null
  category_status: "active" | "archived" | null
}

export type Supplier = {
  supplier_code: string
  version: number
  business_id?: string
  category_id?: string | null
  alternative_phone?: string | null
  city?: string | null
  province?: string | null
  country?: string | null
  postcode?: string | null
  tax_registration_status?: string | null
  payment_terms?: string | null
  cnic_masked?: string | null
  ntn_masked?: string | null
  strn_masked?: string | null
  created_at?: string
  updated_at?: string
  id: string
  name: string
  contact_person: string | null
  phone: string | null
  email: string | null
  address: string | null
  notes: string | null
  status: string
}

export type SupplierFormState = {
  category_id?: string
  alternative_phone?: string
  city?: string
  province?: string
  country?: string
  postcode?: string
  tax_registration_status?: string
  payment_terms?: string
  cnic?: string
  ntn?: string
  strn?: string
  name: string
  contact_person: string
  phone: string
  email: string
  address: string
  notes: string
  status: string
}

export const emptySupplierForm: SupplierFormState = {
  category_id: "",
  alternative_phone: "",
  city: "",
  province: "",
  country: "PK",
  postcode: "",
  tax_registration_status: "",
  payment_terms: "",
  cnic: "",
  ntn: "",
  strn: "",
  name: "",
  contact_person: "",
  phone: "",
  email: "",
  address: "",
  notes: "",
  status: "active",
}

export const supplierStatusOptions = ["active", "inactive", "archived"]

export type SupplierCategory = {
  id: string
  name: string
  status: "active" | "archived"
  version: number
  created_at: string
  updated_at: string
}
