"use client"

import { AlertDialog, AlertDialogContent, AlertDialogHeader, AlertDialogTitle,
  AlertDialogDescription, AlertDialogFooter, AlertDialogAction, AlertDialogCancel } from "@/components/ui/alert-dialog"
import type { Supplier } from "@/app/(app)/suppliers/_lib/supplier-types"

type ArchiveSupplierDialogProps = {
  supplier: Supplier; archiving: boolean; disabled?: boolean; onCancel: () => void; onConfirm: () => void
}

export function ArchiveSupplierDialog({ supplier, archiving, disabled = false, onCancel, onConfirm }: ArchiveSupplierDialogProps) {
  return <AlertDialog open onOpenChange={open => { if (!open && !archiving) onCancel() }}>
    <AlertDialogContent>
      <AlertDialogHeader>
        <AlertDialogTitle>Archive Supplier</AlertDialogTitle>
        <AlertDialogDescription>
          Archive {supplier.name}? This keeps the record but removes it from active supplier workflows.
        </AlertDialogDescription>
      </AlertDialogHeader>
      <AlertDialogFooter>
        <AlertDialogCancel disabled={archiving}>Cancel</AlertDialogCancel>
        <AlertDialogAction variant="destructive" disabled={disabled || archiving} loading={archiving} loadingText="Archiving..." onClick={onConfirm}>Archive</AlertDialogAction>
      </AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
}
