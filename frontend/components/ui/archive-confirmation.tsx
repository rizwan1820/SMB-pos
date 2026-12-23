"use client"

import { Archive } from "lucide-react"
import {
  AlertDialog,
  AlertDialogContent,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogCancel,
  AlertDialogAction,
} from "@/components/ui/alert-dialog"

export function ArchiveConfirmation({
  name,
  resource,
  disabled = false,
  associationLabel = "product",
  onCancel,
  onConfirm,
}: {
  name: string
  resource: string
  disabled?: boolean
  associationLabel?: "product" | "supplier"
  onCancel: () => void
  onConfirm: () => void
}) {
  return (
    <AlertDialog
      open
      onOpenChange={open => {
        if (!open) onCancel()
      }}
    >
      <AlertDialogContent className="sm:max-w-md">
        <AlertDialogHeader>
          <div className="mb-2 flex size-11 items-center justify-center rounded-lg bg-destructive/10 text-destructive">
            <Archive className="size-5" aria-hidden="true" />
          </div>
          <AlertDialogTitle className="text-lg">
            Archive {resource}?
          </AlertDialogTitle>
          <AlertDialogDescription className="break-words">
            Are you sure you want to archive <strong>{name}</strong>?
            Existing {associationLabel} associations will be retained.
            This record will no longer be available for new assignments.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel type="button">
            Cancel
          </AlertDialogCancel>
          <AlertDialogAction
            type="button"
            variant="destructive"
            disabled={disabled}
            onClick={onConfirm}
          >
            Archive {resource}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
