"use client"

import { useLayoutEffect, useRef, useState, useSyncExternalStore } from "react"
import { useQueryClient } from "@tanstack/react-query"

import {
  currentSessionGeneration,
  assertCurrentSession,
  subscribeSessionRetirement,
} from "@/components/session-cache"

import {
  createSupplierCategory,
  prepareSupplierCategoryCreation,
  updateSupplierCategory,
  archiveSupplierCategory,
  SupplierRequestError,
  getSupplierCategoryProfile,
  validateCategorySnapshot,
} from "./supplier-api"

import type { SupplierCategory } from "./supplier-types"
import { useWorkspaceIdentity } from "@/components/workspace-identity"

import {
  type CategoryCreationAttempt,
  synchronizeCategoryRecovery,
  subscribeCategoryRecovery,
  getCategoryRecovery,
  getEmptyCategoryRecovery,
  beginCategoryCreationAttempt,
finishCategoryCreationAttempt,
setCategoryMutationRecovery,
beginCategoryMutation,
finishCategoryMutation,
} from "./supplier-category-recovery"

export function useSupplierCategoryMutations(
  canManage: boolean,
  canDispatch?: () => boolean,
) {
  const queryClient = useQueryClient()
  const lock = useRef(false)
  const identity = useWorkspaceIdentity()
  const scope = JSON.stringify([
    identity.id,
    identity.business_id,
    identity.role_id,
  ])
  const sessionGeneration = useSyncExternalStore(
    subscribeSessionRetirement,
    currentSessionGeneration,
    currentSessionGeneration,
  )
  const scopeRef = useRef(scope)
  const generationRef = useRef(sessionGeneration)

  const recovery = useSyncExternalStore(
    subscribeCategoryRecovery,
    () => getCategoryRecovery(scope),
    getEmptyCategoryRecovery,
  )
  const access = useRef(canManage)
  const revision = useRef(0)
  const mounted = useRef(false)

  useLayoutEffect(() => {
    mounted.current = true

    return () => {
      mounted.current = false
      revision.current += 1
    }
  }, [])

  useLayoutEffect(() => {
    if (access.current !== canManage) {
      access.current = canManage
      revision.current += 1
    }
  }, [canManage])

  const [localBusy, setBusy] = useState(false)
  const busy = localBusy || recovery.busy
  const [error, setError] = useState<string | null>(null)
  const [conflict, setConflict] = useState(false)
  const unresolvedName = recovery.attempt?.name ?? null

  useLayoutEffect(() => {
    if (
      scopeRef.current !== scope ||
      generationRef.current !== sessionGeneration
    ) {
      revision.current += 1
      scopeRef.current = scope
      generationRef.current = sessionGeneration
      setError(null)
      setConflict(false)
    }

    synchronizeCategoryRecovery(scope)
  }, [scope, sessionGeneration])

  function clearFeedback() {
    if (lock.current || getCategoryRecovery(scope).mutation) return

    setError(null)
    setConflict(false)
  }

  async function execute(
    operation: () => Promise<SupplierCategory>,
    kind: "create" | "update" | "archive",
    request?: CategoryCreationAttempt,
    retry = false,
    original?: SupplierCategory,
    draftName?: string,
  ): Promise<SupplierCategory | null> {
    if (canDispatch && !canDispatch()) return null

    if (
      !canManage || !access.current ||
      !mounted.current || lock.current || getCategoryRecovery(scope).mutation
    ) return null

    const generation = currentSessionGeneration()
    const operationRevision = revision.current
    const operationScope = scope

    if (
      scopeRef.current !== scope ||
      generationRef.current !== generation
    ) return null

let mutationToken: symbol | null = null

if (kind === "create") {
  if (!request || !beginCategoryCreationAttempt(request, retry)) {
    return null
  }
} else {
  mutationToken = beginCategoryMutation(scope, generation)

  if (!mutationToken) return null
}

let resolved = false

    function canPublish() {
      return (
        mounted.current &&
        access.current &&
        revision.current === operationRevision &&
        scopeRef.current === operationScope &&
        generation === currentSessionGeneration()
      )
    }

    lock.current = true
    setBusy(true)
    setError(null)
    setConflict(false)

    try {
      const result = await operation()

      assertCurrentSession(generation)

      if (kind === "create") {
        if (
          !result ||
          typeof result.id !== "string" ||
          !result.id.trim() ||
          result.status !== "active" ||
          !Number.isSafeInteger(result.version) ||
          result.version < 1
        ) {
          throw new Error("Category creation response could not be verified.")
        }

        resolved = true
      }

      if (!canPublish()) return null
      try {
        await queryClient.invalidateQueries({ queryKey: ["supplier-categories"] }, { throwOnError: true })
      } catch {
        if (canPublish()) setError("Operation confirmed, but the directory could not be refreshed. Reload before another change.")
      }
      return canPublish() ? result : null

    } catch (err) {
      if (generation !== currentSessionGeneration()) {
        return null
      }

      if (original && (!(err instanceof SupplierRequestError) || [408, 409].includes(err.status) || err.status >= 500)) {
        setCategoryMutationRecovery(scope, generation, { original: { ...original }, draftName, current: null })
        if (!canPublish()) return null
        setConflict(true)
        setError("Outcome unconfirmed. Your draft is retained. Verify the current category before another change.")
        return null
      }

      if (!canPublish()) {
        // Preserve unresolved creation attempts for safe replay.
        if (mounted.current) {
          void queryClient.invalidateQueries({
            queryKey: ["supplier-categories"],
          }).catch(() => undefined)
        }
        return null
      }

      if (err instanceof SupplierRequestError) {
        if (kind === "create") {
          const duplicateName =
            err.status === 409 &&
            err.code === "duplicate_category_name"

          if (
            !retry &&
            (duplicateName || [400, 422].includes(err.status))
          ) {
            resolved = true
          }

          if (duplicateName) {
            setError(err.message)

            void queryClient.invalidateQueries({
              queryKey: ["supplier-categories"],
            }).catch(() => undefined)

          } else if (err.status === 409) {
            setError(
              "Category creation conflicts with an existing request. Retry the original request to verify its outcome."
            )
          } else {
            setError(err.message)
          }

        } else if (err.status === 409) {
          setConflict(true)
          setError(
            "Category update conflicts with the current record or an existing name. Reload before trying again."
          )

          void queryClient.invalidateQueries({
            queryKey: ["supplier-categories"],
          }).catch(() => undefined)

        } else {
          setError(err.message)
        }

      } else {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to complete category operation."
        )
      }

      return null

    } finally {
      if (request) {
  finishCategoryCreationAttempt(request, resolved)
}

if (mutationToken) {
  finishCategoryMutation(
    operationScope,
    generation,
    mutationToken,
  )
}

lock.current = false

      lock.current = false

      if (mounted.current) {
        setBusy(false)
      }
    }
  }

  async function create(name: string) {
    if (
      !canManage || !access.current ||
      !mounted.current || lock.current || getCategoryRecovery(scope).mutation
    ) return null

    let body: string

    try {
      body = prepareSupplierCategoryCreation(name)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Invalid category name."
      )
      return null
    }

    const generation = currentSessionGeneration()

    if (
      generationRef.current !== generation ||
      scopeRef.current !== scope
    ) {
      setError(
        "The previous category request belongs to a retired session. Reload and verify the category directory."
      )
      return null
    }

    const current = getCategoryRecovery(scope)

    if (current.busy) return null

    if (current.attempt && current.attempt.body !== body) {
      setError(
        "A previous category request is unresolved. Retry with the original category name."
      )
      return null
    }

    const retry = Boolean(current.attempt)

    const request: CategoryCreationAttempt =
      current.attempt ?? {
        body,
        key: crypto.randomUUID(),
        generation,
        scope,
        name: name.trim(),
      }

    return execute(
      () => createSupplierCategory(
        request.body,
        request.key,
      ),
      "create",
      request,
      retry,
    )
  }

  async function update(
    original: SupplierCategory,
    name: string,
  ) {
    if (
      conflict ||
      getCategoryRecovery(scope).attempt ||
      getCategoryRecovery(scope).busy
    ) return null

    return execute(
      () => updateSupplierCategory(original, name),
      "update", undefined, false, original, name,
    )
  }

  async function archive(original: SupplierCategory) {
    if (
      conflict ||
      getCategoryRecovery(scope).attempt ||
      getCategoryRecovery(scope).busy
    ) return null

    return execute(
      () => archiveSupplierCategory(original),
      "archive", undefined, false, original,
    )
  }

  async function verifyCurrent() {
    const pending = getCategoryRecovery(scope).mutation
    if (!pending || lock.current || !mounted.current || !access.current || !canManage ||
        (canDispatch && !canDispatch())) return
    const expectedGeneration = currentSessionGeneration()
    const expectedRevision = revision.current
    if (generationRef.current !== expectedGeneration || scopeRef.current !== scope) return
    const current = () => mounted.current && access.current && scopeRef.current === scope &&
      revision.current === expectedRevision && currentSessionGeneration() === expectedGeneration &&
      (!canDispatch || canDispatch()) && getCategoryRecovery(scope).mutation === pending
    const verificationToken = beginCategoryMutation(
  scope,
  expectedGeneration,
  true,
)

if (!verificationToken) return

lock.current = true
setBusy(true)

try {
  const row = await getSupplierCategoryProfile(pending.original.id)
      if (!current()) return
      validateCategorySnapshot(row)
      if (row.id !== pending.original.id || row.version < pending.original.version) throw new Error("Invalid recovery")
      setCategoryMutationRecovery(scope, expectedGeneration, { ...pending, current: row })
      setError(`Current category: ${row.name}, ${row.status}, version ${row.version}. The earlier operation remains unconfirmed. Review this state and your retained draft before closing the editor.`)
    } catch {
      if (current()) setError("Verification failed. Your draft is retained. Retry verification; no mutation will be resent.")
    } finally {
  finishCategoryMutation(
    scope,
    expectedGeneration,
    verificationToken,
  )

  lock.current = false
  if (mounted.current) setBusy(false)
}
  }

  function acknowledgeRecovery() {
  const current = getCategoryRecovery(scope)

  if (
    lock.current ||
    current.busy ||
    !mounted.current ||
    !canManage ||
    !access.current ||
    (canDispatch && !canDispatch()) ||
    scopeRef.current !== scope ||
    generationRef.current !== currentSessionGeneration() ||
    !current.mutation?.current
  ) return false

  setCategoryMutationRecovery(
    scope,
    currentSessionGeneration(),
    null,
  )

  setConflict(false)
  setError(null)

  return true
}
  return {
    busy,
    uncertain: recovery.mutation,
    verifyCurrent,
    acknowledgeRecovery,
    error,
    conflict,
    unresolvedName,
    clearFeedback,
    create,
    update,
    archive,
  }
}
