"use client"

import { ReactivateSupplierAction } from "@/app/(app)/suppliers/_components/reactivate-supplier-action"
import Link from "next/link"
import { useParams } from "next/navigation"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useState, useRef, useLayoutEffect, useSyncExternalStore, type FormEvent } from "react"
import { useSupplierPermissions } from "../_lib/use-supplier-permissions"
import { SupplierFormDialog } from "../_components/supplier-form-dialog"
import {
  type Supplier,
  type SupplierFormState,
} from "../_lib/supplier-types"
import {
  currentSessionGeneration,
  assertCurrentSession,
  subscribeSessionRetirement,
} from "@/components/session-cache"
import { ArrowLeft } from "lucide-react"
import { useWorkspaceIdentity } from "@/components/workspace-identity"
import { Button } from "@/components/ui/button"
import { Feedback } from "@/components/ui/feedback"
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  getSupplierProfile,
  supplierToForm,
  updateSupplier,
  SupplierRequestError,
  validateSupplierSnapshot,
} from "../_lib/supplier-api"

function Detail({
  label,
  value,
}: {
  label: string
  value?: string | null
}) {
  return (
    <div className="min-w-0 space-y-1">
      <p className="text-sm text-muted-foreground">{label}</p>
      <p className="whitespace-pre-wrap break-words text-sm font-medium">
        {value || "Not provided"}
      </p>
    </div>
  )
}

export default function SupplierProfilePage() {
  const { supplierId } = useParams<{ supplierId: string }>()
  const identity = useWorkspaceIdentity()
  const permissions = useSupplierPermissions()
  const queryClient = useQueryClient()

  const [editingSupplier, setEditingSupplier] = useState<Supplier | null>(null)
  const [form, setForm] = useState<SupplierFormState | null>(null)
  const [saving, setSaving] = useState(false)
  const [opening, setOpening] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [conflict, setConflict] = useState(false)
  const mutationLock = useRef<symbol | null>(null)
  const editGeneration = useRef(-1)
  const [editSnapshot, setEditSnapshot] = useState<{ scope: string; generation: number } | null>(null)
  const canEdit = permissions.canRead && permissions.canUpdate

  const generation = useSyncExternalStore(
    subscribeSessionRetirement,
    currentSessionGeneration,
    currentSessionGeneration,
  )

  const scope = JSON.stringify([
    identity.id,
    identity.business_id,
    identity.role_id,
    supplierId,
    generation,
  ])

  const editAccess = useRef(canEdit)
  const editScope = useRef(scope)
  const editRevision = useRef(0)
  const mounted = useRef(false)

  useLayoutEffect(() => {
    mounted.current = true

    return () => {
      mounted.current = false
      editRevision.current += 1
      mutationLock.current = null
    }
  }, [])

  useLayoutEffect(() => {
    const scopeChanged = editScope.current !== scope
    const accessChanged = editAccess.current !== canEdit

    editScope.current = scope
    editAccess.current = canEdit

    if (scopeChanged || accessChanged) {
      editRevision.current += 1
      editGeneration.current = -1
      mutationLock.current = null

      setEditingSupplier(null)
      setForm(null)
      setFormError(null)
      setActionError(null)
      setConflict(false)
      setOpening(false)
      setSaving(false)
    }
  }, [scope, canEdit])

  function isCurrentOperation(
    token: symbol,
    revision: number,
    expectedGeneration: number,
  ) {
    return (
      mounted.current &&
      editAccess.current &&
      editScope.current === scope &&
      editRevision.current === revision &&
      mutationLock.current === token &&
      currentSessionGeneration() === expectedGeneration
    )
  }

  const profileQuery = useQuery({
    queryKey: [
      "suppliers",
      "profile",
      identity.id,
      identity.business_id,
      identity.role_id,
      supplierId,
    ],
    queryFn: async ({ signal }) => {
      const result = await getSupplierProfile(supplierId, signal)
      validateSupplierSnapshot(result)
      if (result.id !== supplierId || result.business_id !== identity.business_id) {
        throw new Error("Supplier profile identity could not be verified.")
      }
      return result
    },
    enabled: Boolean(supplierId) && permissions.canRead,
    staleTime: 0,
    refetchOnMount: "always",
    retry: false,
  })

  const supplier =
    permissions.canRead &&
    profileQuery.isSuccess &&
    !profileQuery.isError &&
    !profileQuery.isFetching &&
    !profileQuery.isPlaceholderData &&
    profileQuery.data.id === supplierId
      ? profileQuery.data
      : null

  const categoryId = supplier?.category_id ?? ""

  const categoryName = !categoryId
    ? "Uncategorized"
    : supplier?.category_name && supplier.category_status
      ? supplier.category_name +
        (supplier.category_status === "archived" ? " (archived)" : "")
      : "Category unavailable"

  async function openEdit() {
    if (
      !permissions.mutationsReady ||
      !permissions.canDispatchMutation("suppliers.read", "suppliers.update")
    ) return
    if (
      !canEdit ||
      !mounted.current ||
      !editAccess.current ||
      editScope.current !== scope ||
      generation !== currentSessionGeneration() ||
      !supplier ||
      supplier.status !== "active" ||
      mutationLock.current
    ) return

    const token = Symbol("open-supplier-edit")
    const revision = editRevision.current

    mutationLock.current = token
    setOpening(true)
    setActionError(null)

    try {
      const result = await profileQuery.refetch()
      assertCurrentSession(generation)

      if (!isCurrentOperation(token, revision, generation)) return

      if (
        !result.isSuccess ||
        !result.data ||
        result.data.id !== supplierId ||
        result.data.status !== "active"
      ) {
        throw new Error("Unable to verify an active supplier.")
      }

      if (
        !permissions.canDispatchMutation("suppliers.read", "suppliers.update")
      ) return

      editGeneration.current = generation
      setEditSnapshot({ scope, generation })
      setEditingSupplier(result.data)
      setForm(supplierToForm(result.data))
      setFormError(null)
      setConflict(false)

    } catch {
      if (isCurrentOperation(token, revision, generation)) {
        setActionError("Unable to refresh supplier. Please try again.")
      }
    } finally {
      if (mutationLock.current === token) {
        mutationLock.current = null

        if (mounted.current) setOpening(false)
      }
    }
  }

  function closeEdit() {
    if (mutationLock.current) return

    editGeneration.current = -1
    setEditingSupplier(null)
    setForm(null)
    setFormError(null)
    setConflict(false)
  }

  async function recoverEdit(token: symbol, revision: number, expectedGeneration: number) {
    if (!editingSupplier) return
    try {
      const result = await profileQuery.refetch()
      assertCurrentSession(expectedGeneration)
      if (!isCurrentOperation(token, revision, expectedGeneration)) return
      if (!permissions.canDispatchMutation("suppliers.read", "suppliers.update")) return
      if (!result.isSuccess) throw new Error("Recovery unavailable")
      validateSupplierSnapshot(result.data)
      if (result.data.id !== editingSupplier.id ||
          result.data.business_id !== editingSupplier.business_id ||
          result.data.supplier_code !== editingSupplier.supplier_code ||
          result.data.version < editingSupplier.version) throw new Error("Invalid recovery")
      setFormError(
        `Current supplier verified: ${result.data.status}, version ${result.data.version}. ` +
        "The earlier save was not confirmed. Your draft is retained; compare with the current profile, then close and reopen Edit Supplier before making another change."
      )
    } catch {
      if (isCurrentOperation(token, revision, expectedGeneration)) {
        setFormError("Save outcome remains unconfirmed. Your draft is retained. Retry verification before making another change.")
      }
    }
  }

  async function retryEditVerification() {
    if (!conflict || mutationLock.current || !editingSupplier ||
        editGeneration.current !== generation || generation !== currentSessionGeneration() ||
        !permissions.canDispatchMutation("suppliers.read", "suppliers.update")) return
    const token = Symbol("recover-supplier-edit")
    const revision = editRevision.current
    mutationLock.current = token
    setSaving(true)
    try {
      await recoverEdit(token, revision, generation)
    } finally {
      if (mutationLock.current === token) {
        mutationLock.current = null
        if (mounted.current) setSaving(false)
      }
    }
  }

  async function saveEdit(event: FormEvent<HTMLFormElement>) {
    if (
      !permissions.mutationsReady ||
      !permissions.canDispatchMutation("suppliers.read", "suppliers.update")
    ) {
      event.preventDefault()
      return
    }

    event.preventDefault()

    if (
      !canEdit ||
      !mounted.current ||
      !editAccess.current ||
      editScope.current !== scope ||
      generation !== currentSessionGeneration() ||
      !editingSupplier ||
      !form ||
      conflict ||
      editingSupplier.id !== supplierId ||
      mutationLock.current ||
      editGeneration.current !== generation
    ) return

    const token = Symbol("save-supplier-edit")
    const revision = editRevision.current

    mutationLock.current = token
    setSaving(true)
    setFormError(null)

    try {
      const confirmed = await updateSupplier(editingSupplier, form)
      assertCurrentSession(generation)

      if (!isCurrentOperation(token, revision, generation)) return

      editGeneration.current = -1
      setEditingSupplier(null)
      setForm(null)
      setConflict(false)

      // Refresh supplier queries after a confirmed mutation.
      // Refresh failures must not be reported as failed writes.
      try {
        await queryClient.invalidateQueries({
          queryKey: ["suppliers"],
        }, {
          throwOnError: true,
        })
      } catch {
        if (isCurrentOperation(token, revision, generation)) {
          setActionError(
            `${confirmed.version === editingSupplier.version ? "Supplier unchanged" : "Supplier updated"}, but the profile could not be refreshed. Reload before editing again.`
          )
        }
      }

    } catch (error) {
      if (!isCurrentOperation(token, revision, generation)) return

      if (
        error instanceof SupplierRequestError &&
        error.status === 409
      ) {
        setConflict(true)
        setFormError(
          "This supplier has changed. The earlier save outcome may be unknown. Your draft is retained; verify the current record before closing and reopening Edit Supplier."
        )
      } else if (!(error instanceof SupplierRequestError) || error.status >= 500 || error.status === 408) {
        setConflict(true)
        await recoverEdit(token, revision, generation)
      } else {
        setFormError(
          error instanceof Error
            ? error.message
            : "Unable to update supplier."
        )
      }
    } finally {
      if (mutationLock.current === token) {
        mutationLock.current = null

        if (mounted.current) setSaving(false)
      }
    }
  }

  return (
    <section className="space-y-5">
      <Link
        href="/suppliers"
        className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        Back to Suppliers
      </Link>

      {actionError ? <Feedback>{actionError}</Feedback> : null}

      {permissions.isLoading ? (
        <p role="status" className="text-sm text-muted-foreground">
          Verifying supplier permissions...
        </p>
      ) : !permissions.verified ? (
        <div className="space-y-3">
          <Feedback>
            {permissions.isError
              ? "Unable to verify supplier permissions."
              : "Verifying supplier permissions..."}
          </Feedback>
          {permissions.isError ? (
            <Button variant="outline"
              onClick={() => void permissions.refetch()}>
              Retry
            </Button>
          ) : null}
        </div>
      ) : !permissions.canRead ? (
        <Feedback>You do not have permission to view this supplier.</Feedback>
      ) : profileQuery.isFetching ? (
        <p role="status">Loading supplier profile...</p>
      ) : profileQuery.isError ? (
        <div className="space-y-3">
          <Feedback>
            {profileQuery.error instanceof Error
              ? profileQuery.error.message
              : "Unable to load supplier profile."}
          </Feedback>
          <Button
            variant="outline"
            onClick={() => void profileQuery.refetch()}
          >
            Retry
          </Button>
        </div>
      ) : supplier ? (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="break-words text-2xl font-semibold">
                {supplier.name}
              </h1>
              <p className="mt-1 text-sm text-muted-foreground">
                Supplier profile
              </p>
            </div>
            <span className="rounded-md bg-muted px-3 py-1 text-sm font-medium capitalize">
              {supplier.status}
            </span>

            <ReactivateSupplierAction supplier={supplier}
                scope={JSON.stringify([identity.id, identity.business_id, identity.role_id, currentSessionGeneration()])}
                allowed={permissions.canRead && permissions.canReactivate}
                ready={permissions.mutationsReady}
                canDispatch={permissions.canDispatchMutation} />
            {canEdit && supplier.status === "active" ? (
              <Button onClick={() => void openEdit()}
                disabled={!permissions.mutationsReady || opening || saving}>
                {opening ? "Verifying..." : "Edit Supplier"}
              </Button>
            ) : null}
          </div>

          {supplier.status === "inactive" && (
            <Feedback>
              This supplier is inactive. Historical information remains available.
              Reactivation is required before editing or new transactions.
            </Feedback>
          )}

          {supplier.status === "archived" && (
            <Feedback>
              This supplier is archived. Historical information remains available.
            </Feedback>
          )}

          <Card className="rounded-lg">
            <CardHeader className="border-b">
              <CardTitle>General information</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-5 pt-5 sm:grid-cols-2">
              <Detail label="Supplier code" value={supplier.supplier_code} />
              <Detail label="Supplier name" value={supplier.name} />
              <Detail label="Category" value={categoryName} />
              <Detail label="Contact person" value={supplier.contact_person} />
              <Detail label="Phone" value={supplier.phone} />
              <Detail label="Alternative phone" value={supplier.alternative_phone} />
              <Detail label="Email" value={supplier.email} />
            </CardContent>
          </Card>

          <Card className="rounded-lg">
            <CardHeader className="border-b">
              <CardTitle>Business and tax information</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-5 pt-5 sm:grid-cols-2">
              <Detail label="CNIC" value={supplier.cnic_masked} />
              <Detail label="NTN" value={supplier.ntn_masked} />
              <Detail label="STRN" value={supplier.strn_masked} />
              <Detail label="Tax registration status" value={supplier.tax_registration_status} />
            </CardContent>
          </Card>

          <Card className="rounded-lg">
            <CardHeader className="border-b">
              <CardTitle>Address information</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-5 pt-5 sm:grid-cols-2">
              <Detail label="Address" value={supplier.address} />
              <Detail label="City" value={supplier.city} />
              <Detail label="Province" value={supplier.province} />
              <Detail label="Country" value={supplier.country} />
              <Detail label="Postcode" value={supplier.postcode} />
            </CardContent>
          </Card>

          <Card className="rounded-lg">
            <CardHeader className="border-b">
              <CardTitle>Payment terms and notes</CardTitle>
            </CardHeader>
            <CardContent className="space-y-5 pt-5">
              <Detail label="Payment terms" value={supplier.payment_terms} />
              <Detail label="Notes" value={supplier.notes} />
            </CardContent>
          </Card>
        </>
      ) : (
        <Feedback>Supplier profile unavailable.</Feedback>
      )}
      {canEdit && editingSupplier && form &&
        editSnapshot?.scope === scope &&
        editingSupplier.id === supplierId &&
        editSnapshot.generation === generation &&
        generation === currentSessionGeneration() ? (
        <SupplierFormDialog
          form={form}
          saving={saving}
          formError={formError}
          editingSupplier={editingSupplier}
          canReadCategories={permissions.canRead}
          mutationsReady={permissions.mutationsReady}
          submissionBlocked={conflict || !permissions.mutationsReady}
          onFormChange={setForm}
          onClose={closeEdit}
          onSubmit={saveEdit}
          onRecover={conflict ? retryEditVerification : undefined}
        />
      ) : null}
    </section>
  )
}
