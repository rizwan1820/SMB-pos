"use client"

import { FormEvent, useLayoutEffect, useRef, useState } from "react"
import { Plus } from "lucide-react"
import { useSupplierCategoryMutations } from "../_lib/use-supplier-category-mutations"
import { getSupplierCategoryProfile } from "../_lib/supplier-api"
import {
  currentSessionGeneration,
  assertCurrentSession,
} from "@/components/session-cache"
import { Button } from "@/components/ui/button"
import { FormDialog } from "@/components/ui/dialog"
import { Feedback } from "@/components/ui/feedback"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { SupplierCategoryPicker } from "./supplier-category-picker"
import type {
  Supplier,
  SupplierFormState,
} from "../_lib/supplier-types"

type SupplierFormDialogProps = {
  editingSupplier: Supplier | null
  canReadCategories?: boolean
  canCreateCategories?: boolean
  mutationsReady?: boolean
  canDispatchCategoryMutation?: () => boolean
  submissionBlocked?: boolean
  onRecover?: () => Promise<void>
  form: SupplierFormState
  formError: string | null
  saving: boolean
  onFormChange: (form: SupplierFormState) => void
  onClose: () => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void | Promise<void>
}

export function SupplierFormDialog({
  editingSupplier,
  canReadCategories = false,
  canCreateCategories = false,
  mutationsReady = true,
  canDispatchCategoryMutation,
  submissionBlocked = false,
  onRecover,
  form,
  formError,
  saving,
  onFormChange,
  onClose,
  onSubmit,
}: SupplierFormDialogProps) {
  const inFlight = useRef(false)
  const [pending, setPending] = useState(false)
  const [validationError, setValidationError] = useState<string | null>(null)
  const canCreateCategory =
    !editingSupplier &&
    canReadCategories &&
    canCreateCategories

  const categoryMutations =
    useSupplierCategoryMutations(canCreateCategory, canDispatchCategoryMutation)

  const [categoryOpen, setCategoryOpen] = useState(false)
  const [categoryName, setCategoryName] = useState("")
  const [categoryPending, setCategoryPending] = useState(false)
  const [categoryError, setCategoryError] =
    useState<string | null>(null)

  const categoryLock = useRef(false)
  const categoryAccess = useRef(canCreateCategory)
  const categoryRevision = useRef(0)
  const categoryMounted = useRef(false)
  const [categoryPermission, setCategoryPermission] = useState(canCreateCategory)
  if (categoryPermission !== canCreateCategory) {
    setCategoryPermission(canCreateCategory)
    if (!canCreateCategory) {
      setCategoryOpen(false)
      setCategoryName("")
      setCategoryError(null)
    }
  }

  useLayoutEffect(() => {
    categoryMounted.current = true

    return () => {
      categoryMounted.current = false
      categoryRevision.current += 1
    }
  }, [])

  useLayoutEffect(() => {
    if (categoryAccess.current !== canCreateCategory) {
      categoryAccess.current = canCreateCategory
      categoryRevision.current += 1
    }

  }, [canCreateCategory])

  const categoryBusy =
    categoryPending || categoryMutations.busy

  const busy = saving || pending || categoryBusy

  const categoryRecoveryRequired =
    canCreateCategory &&
    Boolean(categoryMutations.unresolvedName)

  const categorySubmissionBlocked =
    (canCreateCategory && categoryOpen) ||
    categoryRecoveryRequired

  async function createAndSelectCategory() {
    if (!mutationsReady) return
    if (
      !canCreateCategory ||
      !categoryAccess.current ||
      !categoryMounted.current ||
      categoryLock.current ||
      inFlight.current ||
      busy
    ) return

    const name =
      categoryMutations.unresolvedName ??
      categoryName.trim()

    if (!name) return

    const generation = currentSessionGeneration()
    const revision = categoryRevision.current

    function canPublish() {
      return (
        categoryMounted.current &&
        categoryAccess.current &&
        categoryRevision.current === revision &&
        currentSessionGeneration() === generation
      )
    }

    categoryLock.current = true
    setCategoryPending(true)
    setCategoryError(null)

    try {
      const created = await categoryMutations.create(name)

      if (!created || !canPublish()) return

      assertCurrentSession(generation)

      const verified =
        await getSupplierCategoryProfile(created.id)

      assertCurrentSession(generation)

      if (!canPublish()) return

      if (
        verified.id !== created.id ||
        verified.status !== "active"
      ) {
        setCategoryError(
          "Category created but is no longer available for selection. Select an active category instead."
        )
        setCategoryName("")
        return
      }

      onFormChange({
        ...form,
        category_id: verified.id,
      })

      setCategoryName("")
      setCategoryOpen(false)

    } catch {
      if (!canPublish()) return

      setCategoryName("")
      setCategoryError(
        "Category creation could not be verified for selection. Check the category picker before creating another."
      )

    } finally {
      categoryLock.current = false

      if (categoryMounted.current) {
        setCategoryPending(false)
      }
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (
      busy ||
      inFlight.current ||
      categoryLock.current ||
      categorySubmissionBlocked ||
      submissionBlocked
    ) return

    if (!form.name.trim()) {
      setValidationError("Supplier name is required.")
      return
    }

    setValidationError(null)
    inFlight.current = true
    setPending(true)

    try {
      await onSubmit(event)
    } finally {
      inFlight.current = false
      setPending(false)
    }
  }

  function field(
    key: keyof SupplierFormState,
    label: string,
    maxLength: number,
    options: {
      required?: boolean
      type?: string
      placeholder?: string
    } = {},
  ) {
    return (
      <div className="space-y-2">
        <Label htmlFor={`supplier-${key}`}>
          {label}
        </Label>
        <Input
          id={`supplier-${key}`}
          type={options.type ?? "text"}
          required={options.required}
          maxLength={maxLength}
          placeholder={options.placeholder}
          value={form[key] ?? ""}
          onChange={(event) =>
            onFormChange({
              ...form,
              [key]: event.target.value,
            })
          }
        />
      </div>
    )
  }

  const sectionClass = "rounded-lg border p-3"
  const summaryClass = "cursor-pointer text-sm font-medium"
  const fieldsClass = "mt-4 grid gap-4 sm:grid-cols-2"

  return (
    <FormDialog
      title={editingSupplier ? "Edit Supplier" : "Add Supplier"}
      description={
        editingSupplier
          ? "Update this supplier record."
          : "Only the supplier name is required."
      }
      busy={busy || categoryRecoveryRequired}
      onClose={() => {
        if (
          categoryLock.current ||
          inFlight.current ||
          busy ||
          categoryRecoveryRequired
        ) return

        onClose()
      }}
      className="max-w-2xl"
    >
      <form onSubmit={submit}>
        <fieldset disabled={busy} className="space-y-4">
          <div className="max-h-[60vh] space-y-4 overflow-y-auto px-1">
            {field("name", "Supplier name", 255, {
              required: true,
              placeholder: "Enter supplier name",
            })}

            {canReadCategories ? (
              <div className="space-y-2">
                <Label>Supplier category (optional)</Label>

                <SupplierCategoryPicker
                  label="Supplier category"
                  placeholder="Select category"
                  value={form.category_id ?? ""}
                  activeOnly
                  disabled={busy}
                  onChange={(categoryId) =>
                    onFormChange({
                      ...form,
                      category_id: categoryId,
                    })
                  }
                />

                {canCreateCategory && (
                  <div className="space-y-2">
                    {!categoryOpen &&
                     !categoryMutations.unresolvedName ? (
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        disabled={busy}
                        onClick={() => {
                          categoryMutations.clearFeedback()
                          setCategoryError(null)
                          setCategoryOpen(true)
                        }}
                      >
                        <Plus aria-hidden="true" />
                        New Category
                      </Button>
                    ) : (
                      <div className="space-y-3 rounded-lg border p-3">
                        <Label htmlFor="inline-category-name">
                          New category name
                        </Label>

                        <Input
                          id="inline-category-name"
                          maxLength={100}
                          placeholder="Enter category name"
                          value={
                            categoryMutations.unresolvedName ??
                            categoryName
                          }
                          disabled={
                            busy ||
                            Boolean(categoryMutations.unresolvedName)
                          }
                          onChange={event =>
                            setCategoryName(event.target.value)
                          }
                          onKeyDown={event => {
                            if (event.key === "Enter") {
                              event.preventDefault()
                              void createAndSelectCategory()
                            }
                          }}
                        />

                        {categoryMutations.error && (
                          <Feedback>
                            {categoryMutations.error}
                          </Feedback>
                        )}

                        {categoryError && (
                          <Feedback>{categoryError}</Feedback>
                        )}

                        {categoryMutations.unresolvedName && !categoryBusy && (
                          <p className="text-xs text-muted-foreground">
                            Retry the original category request before
                            continuing supplier registration.
                          </p>
                        )}

                        <div className="flex flex-wrap justify-end gap-2">
                          <Button
                            type="button"
                            variant="outline"
                            disabled={
                              busy ||
                              Boolean(categoryMutations.unresolvedName)
                            }
                            onClick={() => {
                              if (categoryLock.current) return

                              setCategoryOpen(false)
                              setCategoryName("")
                              setCategoryError(null)
                              categoryMutations.clearFeedback()
                            }}
                          >
                            Cancel
                          </Button>

                          <Button
                            type="button"
                            disabled={
                              !mutationsReady ||
                              busy ||
                              !(
                                categoryMutations.unresolvedName ??
                                categoryName.trim()
                              )
                            }
                            onClick={() =>
                              void createAndSelectCategory()
                            }
                          >
                            {categoryBusy
                              ? "Processing..."
                              : categoryMutations.unresolvedName
                                ? "Retry Original Request"
                                : "Create & Select"}
                          </Button>
                        </div>

                        <p className="text-xs text-muted-foreground">
                          A created category remains available even if
                          supplier registration is cancelled.
                        </p>
                      </div>
                    )}
                  </div>
                )}

                <p className="text-xs text-muted-foreground">
                  {editingSupplier
                    ? "Keep, change or remove the existing category."
                    : "You can register a supplier without assigning a category."}
                </p>
              </div>
            ) : null}

            {!canCreateCategory &&
              categoryMutations.unresolvedName && (
                <Feedback>
                  A previous category request could not be confirmed.
                  Category creation access is currently unavailable.
                  You may continue supplier registration if permitted.
                  Verify the category directory when access is restored.
                </Feedback>
              )}

            <div className="grid gap-4 sm:grid-cols-2">
              {field("contact_person", "Contact person", 255)}
              {field("phone", "Phone", 50, { type: "tel" })}
            </div>

            <details className={sectionClass}>
              <summary className={summaryClass}>
                Additional contact information
              </summary>
              <div className={fieldsClass}>
                {field("alternative_phone", "Alternative phone", 50, {
                  type: "tel",
                })}
                {field("email", "Email", 255)}
              </div>
            </details>

            <details className={sectionClass}>
              <summary className={summaryClass}>
                Business &amp; tax information
              </summary>

              {editingSupplier ? (
                <div className="mt-3 space-y-1 text-xs text-muted-foreground">
                  <p>Leave identifier fields blank to preserve existing values.</p>
                  <p>Current CNIC: {editingSupplier.cnic_masked ?? "Not provided"}</p>
                  <p>Current NTN: {editingSupplier.ntn_masked ?? "Not provided"}</p>
                  <p>Current STRN: {editingSupplier.strn_masked ?? "Not provided"}</p>
                </div>
              ) : null}

              <div className={fieldsClass}>
                {field("cnic", "CNIC", 50)}
                {field("ntn", "NTN", 50)}
                {field("strn", "STRN", 50)}
                {field("tax_registration_status", "Tax registration status", 50)}
              </div>
            </details>

            <details className={sectionClass}>
              <summary className={summaryClass}>
                Address information
              </summary>
              <div className={fieldsClass}>
                <div className="sm:col-span-2">
                  {field("address", "Address", 500)}
                </div>
                {field("city", "City", 100)}
                {field("province", "Province / State", 100)}
                {field("country", "Country", 100)}
                {field("postcode", "Postal code", 30)}
              </div>
            </details>

            <details className={sectionClass}>
              <summary className={summaryClass}>
                Payment terms &amp; notes
              </summary>
              <div className="mt-4 space-y-4">
                {field("payment_terms", "Payment terms", 255, {
                  placeholder: "e.g. Net 30 days",
                })}

                <div className="space-y-2">
                  <Label htmlFor="supplier-notes">Notes</Label>
                  <Textarea
                    id="supplier-notes"
                    maxLength={2000}
                    value={form.notes}
                    onChange={(event) =>
                      onFormChange({
                        ...form,
                        notes: event.target.value,
                      })
                    }
                  />
                </div>
              </div>
            </details>
          </div>

          {validationError || formError ? (
            <Feedback>{validationError || formError}</Feedback>
          ) : null}
          {onRecover ? (
            <Button type="button" variant="outline" disabled={busy || !mutationsReady}
              onClick={() => void onRecover()}>
              Verify current supplier
            </Button>
          ) : null}

          <div className="flex justify-end gap-2 border-t pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                if (
                  categoryLock.current ||
                  inFlight.current ||
                  busy ||
                  categoryRecoveryRequired
                ) return

                onClose()
              }}
              disabled={
                busy ||
                categoryRecoveryRequired
              }
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={
                submissionBlocked ||
                categorySubmissionBlocked ||
                busy
              }
              loading={saving || pending}
              loadingText="Saving..."
            >
              {editingSupplier ? "Save Changes" : "Create Supplier"}
            </Button>
          </div>
        </fieldset>
      </form>
    </FormDialog>
  )
}
