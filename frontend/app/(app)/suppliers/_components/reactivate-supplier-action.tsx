"use client"

import { useLayoutEffect, useRef, useState } from "react"
import { useQueryClient } from "@tanstack/react-query"
import { currentSessionGeneration } from "@/components/session-cache"
import { Button } from "@/components/ui/button"
import { Feedback } from "@/components/ui/feedback"
import { AlertDialog, AlertDialogContent, AlertDialogHeader, AlertDialogTitle,
  AlertDialogDescription, AlertDialogFooter, AlertDialogAction, AlertDialogCancel } from "@/components/ui/alert-dialog"
import type { Supplier } from "../_lib/supplier-types"
import { getSupplierProfile, reactivateSupplier, SupplierRequestError } from "../_lib/supplier-api"

type Props = {
  supplier: Supplier
  scope: string
  allowed: boolean
  ready: boolean
  canDispatch: (...permissions: string[]) => boolean
}

export function ReactivateSupplierAction(props: Props) {
  // A new identity/session/record gets a fresh controller; pending callbacks
  // from the retired instance cannot publish feedback or invalidate caches.
  return props.allowed ? <Controller key={`${props.scope}:${props.supplier.id}`} {...props} /> : null
}

function Controller({ supplier, allowed, ready, canDispatch }: Props) {
  const client = useQueryClient()
  const [target, setTarget] = useState<Supplier | null>(null)
  const [busy, setBusy] = useState(false)
  const [blocked, setBlocked] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const lock = useRef(false)
  const mounted = useRef(false)
  const access = useRef(allowed)
  const revision = useRef(0)
  const generation = currentSessionGeneration()
  useLayoutEffect(() => {
    mounted.current = true
    return () => { mounted.current = false; revision.current += 1 }
  }, [])
  useLayoutEffect(() => {
    access.current = allowed
    if (!allowed) revision.current += 1
  }, [allowed])
  const permitted = () => access.current && canDispatch("suppliers.read", "suppliers.reactivate")

  async function run(recover: boolean) {
    if (lock.current || !ready || !permitted() || generation !== currentSessionGeneration()) return
    const original = target
    if (!recover && (!original || blocked || original.version !== supplier.version || !["inactive", "archived"].includes(supplier.status))) {
      setTarget(null)
      setBlocked(true)
      setMessage("Supplier changed. Reload before reactivating.")
      return
    }
    lock.current = true
    setBusy(true)
    const started = revision.current
    const current = () => mounted.current && revision.current === started &&
      generation === currentSessionGeneration() && permitted()
    try {
      if (recover) {
        const fresh = await getSupplierProfile(supplier.id)
        if (!current()) return
        if (fresh.id !== supplier.id || fresh.supplier_code !== supplier.supplier_code ||
            !Number.isSafeInteger(fresh.version) || fresh.version < 1 ||
            !["active", "inactive", "archived"].includes(fresh.status)) throw new Error("Unverified supplier")
        await client.invalidateQueries({ queryKey: ["suppliers"] }, { throwOnError: true })
        if (!current()) return
        setTarget(null)
        setBlocked(false)
        setMessage(fresh.status === "active" ? "Supplier is active." : "Supplier refreshed. Confirm again to reactivate.")
      } else {
        await reactivateSupplier(original!)
        if (!current()) return
        setTarget(null)
        setBlocked(true)
        setMessage("Supplier reactivated.")
        try {
          await client.invalidateQueries({ queryKey: ["suppliers"] }, { throwOnError: true })
        } catch {
          if (current()) setMessage("Supplier reactivated, but refresh failed. Reload supplier before continuing.")
        }
      }
    } catch (error) {
      if (!current()) return
      setTarget(null)
      setBlocked(true)
      setMessage(error instanceof SupplierRequestError && [403, 404, 409].includes(error.status)
        ? `${error.message} Reload supplier before another attempt.`
        : "Outcome could not be confirmed. Reload supplier before another attempt.")
    } finally {
      lock.current = false
      if (mounted.current) setBusy(false)
    }
  }

  if (!allowed || !["inactive", "archived"].includes(supplier.status)) return null
  return <div className="space-y-2">
    {message ? <Feedback>{message}</Feedback> : null}
    {blocked ? <Button variant="outline" disabled={busy || !ready} onClick={() => void run(true)}>Reload supplier</Button> :
      <Button variant="outline" disabled={busy || !ready} onClick={() => {
        if (!lock.current && permitted() && generation === currentSessionGeneration()) setTarget({ ...supplier })
      }}>Reactivate</Button>}
    {target ? <AlertDialog open onOpenChange={open => { if (!open && !lock.current) setTarget(null) }}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Reactivate Supplier</AlertDialogTitle>
          <AlertDialogDescription>Reactivate {target.name} ({target.supplier_code})? Its identity and historical category assignment will be preserved.</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={busy}>Cancel</AlertDialogCancel>
          <AlertDialogAction disabled={busy || !ready} loading={busy} loadingText="Reactivating..." onClick={() => void run(false)}>Confirm reactivation</AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog> : null}
  </div>
}
