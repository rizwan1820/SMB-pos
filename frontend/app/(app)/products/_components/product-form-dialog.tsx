"use client"

import { useState } from "react"
import { FormDialog } from "@/components/ui/dialog"
import { ProductForm, type ProductFormProps } from "./product-form"

export function ProductFormDialog(props: ProductFormProps) {
  const [pending, setPending] = useState(false)

  return (
    <FormDialog
      title={props.editingProduct ? "Edit Product" : "Add Product"}
      description={props.editingProduct
        ? "Update this product record."
        : "Create a new product record."}
      busy={props.saving || pending}
      onClose={props.onClose}
      className="max-w-2xl"
    >
      <ProductForm {...props} onBusyChange={setPending} />
    </FormDialog>
  )
}
