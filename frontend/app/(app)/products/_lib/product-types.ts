export type Product = {
  id: string
  category_id: string | null
  brand_id?: string | null
  unit_id?: string | null
  size_id?: string | null
  colour_id?: string | null
  description?: string | null
  model_number?: string | null
  manufacturer_reference?: string | null
  wholesale_price?: string | number | null
  name: string
  sku: string
  barcode: string | null
  cost_price: string | number
  selling_price: string | number
  tax_rate: string | number
  status: string
  low_stock_threshold: string | number
}

export type Category = {
  id: string
  name: string
  status?: string
}

export type OpeningStockDraft = {
  enabled: boolean
  quantity: string
  unitCost: string
}

export type OpeningStockPayload = {
  quantity: string
  opening_unit_cost: string
  effective_date: string
}

export type ProductWithOpeningResult = {
  product: Product
  opening_movement_id: string
}

export type ProductFormState = {
  category_id: string
  brand_id?: string
  unit_id?: string
  size_id?: string
  colour_id?: string
  description?: string
  model_number?: string
  manufacturer_reference?: string
  wholesale_price?: string
  name: string
  sku: string
  barcode: string
  cost_price: string
  selling_price: string
  tax_rate: string
  low_stock_threshold: string
  status: string
}

export const emptyProductForm: ProductFormState = {
  category_id: "",
  brand_id: "",
  unit_id: "",
  size_id: "",
  colour_id: "",
  description: "",
  model_number: "",
  manufacturer_reference: "",
  wholesale_price: "",
  name: "",
  sku: "",
  barcode: "",
  cost_price: "0",
  selling_price: "0",
  tax_rate: "0",
  low_stock_threshold: "0",
  status: "active",
}

export const productStatusOptions = ["active", "archived"]
