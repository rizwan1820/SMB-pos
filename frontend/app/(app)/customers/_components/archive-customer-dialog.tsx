"use client"

import { AlertDialog, AlertDialogContent, AlertDialogHeader, AlertDialogTitle,
  AlertDialogDescription, AlertDialogFooter, AlertDialogAction, AlertDialogCancel } from "@/components/ui/alert-dialog"
import type { Customer } from "@/app/(app)/customers/_lib/customer-types"

type ArchiveCustomerDialogProps = {
  customer: Customer; archiving: boolean; onCancel: () => void; onConfirm: () => void
}

export function ArchiveCustomerDialog({ customer, archiving, onCancel, onConfirm }: ArchiveCustomerDialogProps) {
  return <AlertDialog open onOpenChange={open => { if (!open && !archiving) onCancel() }}>
    <AlertDialogContent>
      <AlertDialogHeader>
        <AlertDialogTitle>Archive Customer</AlertDialogTitle>
        <AlertDialogDescription>
          Archive {customer.name}? This keeps the record but removes it from active customer workflows.
        </AlertDialogDescription>
      </AlertDialogHeader>
      <AlertDialogFooter>
        <AlertDialogCancel disabled={archiving}>Cancel</AlertDialogCancel>
        <AlertDialogAction variant="destructive" loading={archiving} loadingText="Archiving..." onClick={onConfirm}>Archive</AlertDialogAction>
      </AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
}
