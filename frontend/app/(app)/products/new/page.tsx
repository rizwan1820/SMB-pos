"use client"

import { useRef, useState, type FormEvent } from "react"
import { useRouter } from "next/navigation"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useWorkspaceIdentity } from "@/components/workspace-identity"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Feedback } from "@/components/ui/feedback"
import { ProductForm } from "../_components/product-form"
import {
  createProduct,
  productToForm,
  updateProduct,
  ProductRequestError,
  createProductWithOpening,
  prepareProductWithOpening,
  getProductsPage,
} from "../_lib/product-api"
import {
  buildOpeningStock,
  businessToday,
  validateProductPricing,
} from "../_lib/product-validation"
import type { OpeningStockDraft } from "../_lib/product-types"
import {
  productRecoveryScope,
  readProductRecovery,
  reserveProductRecovery,
  markProductUncertain,
  clearProductRecovery,
  isConfirmedProductRejection,
} from "../_lib/product-recovery"
import {
  currentSessionGeneration,
  assertCurrentSession,
} from "@/components/session-cache"
import { emptyProductForm, type ProductFormState, type Product } from "../_lib/product-types"
import { getBusinessSettings } from "@/app/(app)/settings/_lib/settings-api"

export default function NewProductPage() {
  const router = useRouter()
  const identity = useWorkspaceIdentity()
  const queryClient = useQueryClient()

  const scope = productRecoveryScope(identity)
  const [recovered] = useState(() => readProductRecovery(scope))
  const [draft, setDraft] = useState<ProductFormState | null>(
    recovered?.form ?? null
  )
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(
    recovered
      ? "A previous product submission is unconfirmed. Verify its outcome before creating another product."
      : null
  )
  const [saved, setSaved] = useState(false)
  const [createdProduct, setCreatedProduct] = useState<Product | null>(null)
  const [editingCreated, setEditingCreated] = useState(false)
  const [editDraft, setEditDraft] = useState<ProductFormState | null>(null)
  const inFlight = useRef(false)
  const committed = useRef(false)
  const [opening, setOpening] = useState<OpeningStockDraft>(
    recovered?.opening ?? {
      enabled: false,
      quantity: "",
      unitCost: "",
    }
  )

  const openingAttempt = useRef<{
    key: string
    body: string
    date: string
  } | null>(recovered?.attempt ?? null)

  const [uncertain, setUncertain] = useState(Boolean(recovered))
  const [attemptDate, setAttemptDate] = useState<string | null>(
    recovered?.attempt?.date ?? null
  )

  const permissionQuery = useQuery({
    queryKey: ["products", "create-access", identity.id, identity.business_id, identity.role_id],
    queryFn: ({ signal }) => getProductsPage({
      page: 0,
      pageSize: 10,
      search: "",
      categoryId: "all",
      status: "active",
      sortBy: "name",
      sortOrder: "asc",
    }, signal),
    staleTime: 0,
    refetchOnMount: "always",
  })

  const canCreate = permissionQuery.isSuccess &&
    !permissionQuery.isFetching &&
    permissionQuery.data.permissions.includes("products.create")

  const canUpdate = permissionQuery.isSuccess &&
    !permissionQuery.isFetching &&
    permissionQuery.data.permissions.includes("products.update")

  const canPostOpening = canCreate &&
    permissionQuery.data.permissions.includes("inventory.opening.post")

  const settingsQuery = useQuery({
    queryKey: ["business-settings"],
    queryFn: getBusinessSettings,
    enabled: canCreate,
  })

  const form = draft ?? {
    ...emptyProductForm,
    tax_rate: String(settingsQuery.data?.default_tax_rate ?? emptyProductForm.tax_rate),
  }

  async function saveCreatedProduct(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!canUpdate || !createdProduct || !editDraft || inFlight.current) return

    const invalid = validateProductPricing(editDraft)
    if (invalid) {
      setError(invalid)
      return
    }

    const generation = currentSessionGeneration()
    inFlight.current = true
    setSaving(true)
    setError(null)

    try {
      const result = await updateProduct(createdProduct.id, editDraft)
      assertCurrentSession(generation)
      setCreatedProduct(result)
      setEditingCreated(false)

      await Promise.all([
        ["products"],
        ["pos", "products"],
        ["inventory", "products"],
        ["orders", "products"],
        ["returns", "products"],
        ["dashboard"],
        ["reports"],
      ].map(queryKey => queryClient.invalidateQueries({ queryKey })))

      assertCurrentSession(generation)
      router.push("/products")
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to confirm product update.")
    } finally {
      inFlight.current = false
      setSaving(false)
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!canCreate || inFlight.current || committed.current) return

    const submitter = (event.nativeEvent as SubmitEvent).submitter
    const saveAndEdit = submitter instanceof HTMLButtonElement &&
      submitter.value === "save-and-edit" && canUpdate
    if (!settingsQuery.isSuccess) return

    if (!form.name.trim()) {
      setError("Product name is required.")
      return
    }

    if (uncertain && !openingAttempt.current) return

    if (opening.enabled && !canPostOpening) {
      setError("Opening stock permission is required.")
      return
    }

    try {
      if (!openingAttempt.current) {
        const invalid = validateProductPricing(form)
        if (invalid) throw new Error(invalid)

        const payload = buildOpeningStock(opening, identity.timezone)

        if (payload) {
          openingAttempt.current = {
            key: crypto.randomUUID(),
            body: prepareProductWithOpening(form, payload),
            date: payload.effective_date,
          }

          setAttemptDate(payload.effective_date)
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid product details.")
      return
    }

    const existing = readProductRecovery(scope)

    if (existing) {
      if (
        !uncertain ||
        !existing.attempt ||
        existing.attempt.key !== openingAttempt.current?.key ||
        existing.attempt.body !== openingAttempt.current?.body
      ) {
        setError("Another submission requires reconciliation.")
        return
      }
    } else if (!reserveProductRecovery(scope, {
      form: { ...form },
      opening: { ...opening },
      attempt: openingAttempt.current,
      previouslyUncertain: false,
    })) {
      setError("Another submission requires reconciliation.")
      return
    }

    const generation = currentSessionGeneration()
    const previouslyUncertain = Boolean(existing)

    inFlight.current = true
    setSaving(true)
    setError(null)

    try {
      const attempt = openingAttempt.current

      const result = attempt
        ? (await createProductWithOpening(attempt.body, attempt.key)).product
        : await createProduct(form)
      committed.current = true
      clearProductRecovery(scope)
      assertCurrentSession(generation)
      setSaved(true)
      setCreatedProduct(result)

      if (saveAndEdit) {
        setEditDraft(productToForm(result))
        setEditingCreated(true)
      }

      await Promise.all([
        ["products"],
        ["pos", "products"],
        ["inventory", "products"],
        ["orders", "products"],
        ["returns", "products"],
        ["dashboard"],
        ["reports"],
      ].map(queryKey => queryClient.invalidateQueries({ queryKey })))

      assertCurrentSession(generation)
      if (!saveAndEdit) router.push("/products")
    } catch (err) {
      if (committed.current) {
        setError("Product saved. Return to Products to refresh the catalog.")
      } else if (
        err instanceof ProductRequestError &&
        isConfirmedProductRejection(err.status, previouslyUncertain)
      ) {
        clearProductRecovery(scope)
        openingAttempt.current = null
        setAttemptDate(null)
        setUncertain(false)
        setError(err.message)
      } else {
        markProductUncertain(scope)
        setUncertain(true)
        const detail = err instanceof Error ? err.message : "Request failed."

        setError(openingAttempt.current
          ? `${detail} Submission outcome is unconfirmed. Retry only the same submission.`
          : `${detail} Product creation is unconfirmed. Verify the catalog before creating another product.`)
      }
    } finally {
      inFlight.current = false
      setSaving(false)
    }
  }

  const ready = canCreate &&
    settingsQuery.isSuccess

  return (
    <section className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-normal">{editingCreated ? "Edit Product" : "Add Product"}</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Create a product in your business catalog.
        </p>
      </div>

      {saved && editingCreated && createdProduct && editDraft ? (
        <Card className="rounded-lg">
          <CardHeader className="border-b">
            <CardTitle>General</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 pt-5">
            <p className="text-sm text-muted-foreground">
              Product created successfully. Opening stock, if entered,
              has already been recorded.
            </p>
            {permissionQuery.isFetching ? (
              <p>Verifying edit permissions...</p>
            ) : !canUpdate ? (
              <>
                <Feedback>Product editing is unavailable or not permitted.</Feedback>
                <Button onClick={() => router.push("/products")}>
                  Return to Products
                </Button>
              </>
            ) : (
              <ProductForm
                canCreateAttributes={canCreate}
                canUpdateAttributes={canUpdate}
                categories={[]}
                editingProduct={createdProduct}
                form={editDraft}
                formError={error}
                saving={saving}
                onFormChange={setEditDraft}
                onClose={() => {
                  if (!inFlight.current) router.push("/products")
                }}
                onSubmit={saveCreatedProduct}
              />
            )}
          </CardContent>
        </Card>
      ) : saved ? (
        <Card>
          <CardContent className="space-y-4 pt-6">
            <p>Product created successfully.</p>
            {error && <Feedback>{error}</Feedback>}
            <Button onClick={() => router.push("/products")}>
              Return to Products
            </Button>
          </CardContent>
        </Card>
      ) : permissionQuery.isFetching ? (
        <p>Verifying product permissions...</p>
      ) : !canCreate ? (
        <div className="space-y-4">
          <Feedback>Product creation is unavailable or not permitted.</Feedback>
          <Button variant="outline" onClick={() => router.push("/products")}>
            Back to Products
          </Button>
        </div>
      ) : !ready ? (
        <div className="space-y-4">
          {settingsQuery.isError ? (
            <Feedback>Unable to load product settings.</Feedback>
          ) : (
            <p>Loading product settings...</p>
          )}
          <Button variant="outline" onClick={() => router.push("/products")}>
            Back to Products
          </Button>
        </div>
      ) : (
        <Card className="rounded-lg">
          <CardHeader className="border-b">
            <CardTitle>General</CardTitle>
          </CardHeader>
          <CardContent className="pt-5">
            {uncertain && (
              <div className="mb-4 space-y-3">
                <Feedback>
                  Do not create a replacement product until this
                  submission has been reconciled.
                </Feedback>
                <Button
                  type="button"
                  variant="outline"
                  disabled={saving}
                  onClick={() => {
                    if (!inFlight.current) router.push("/products")
                  }}
                >
                  Inspect product catalog
                </Button>
              </div>
            )}
            <ProductForm
              canSaveAndEdit={canUpdate}
              openingStock={opening}
              onOpeningStockChange={setOpening}
              canPostOpening={canPostOpening}
              openingDate={
                attemptDate ??
                businessToday(identity.timezone)
              }
              submissionLocked={uncertain}
              retryOpening={uncertain && attemptDate !== null && canPostOpening}
              canCreateAttributes={canCreate}
              canUpdateAttributes={
                canCreate &&
                permissionQuery.data.permissions.includes("products.update")
              }
              categories={[]}
              editingProduct={null}
              form={form}
              formError={error}
              saving={saving}
              onFormChange={setDraft}
              onClose={() => {
                if (!inFlight.current && !uncertain) router.push("/products")
              }}
              onSubmit={submit}
            />
          </CardContent>
        </Card>
      )}
    </section>
  )
}
