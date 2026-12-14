"use client"

import { Dialog as Primitive } from "@base-ui/react/dialog"
import { X } from "lucide-react"
import type { ReactNode } from "react"
import { cn } from "@/lib/utils"
import { Button } from "./button"

export const Dialog = Primitive.Root
export const DialogTrigger = Primitive.Trigger
export const DialogClose = Primitive.Close
export const DialogTitle = Primitive.Title
export const DialogDescription = Primitive.Description

export function DialogContent({ className, ...props }: Primitive.Popup.Props) {
  return <Primitive.Portal>
    <Primitive.Backdrop className="fixed inset-0 z-50 bg-black/35 transition-opacity duration-200 data-starting-style:opacity-0 data-ending-style:opacity-0 motion-reduce:transition-none" />
    <Primitive.Popup {...props} className={cn("fixed left-1/2 top-1/2 z-50 max-h-[calc(100dvh-2rem)] w-[calc(100%-2rem)] max-w-xl -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-lg border bg-card p-6 text-card-foreground shadow-xl outline-none transition-opacity duration-200 data-starting-style:opacity-0 data-ending-style:opacity-0 motion-reduce:transition-none", className)} />
  </Primitive.Portal>
}

export function FormDialog({ title, description, busy, onClose, className, children }: {
  title: string; description: string; busy: boolean; onClose: () => void; className?: string; children: ReactNode
}) {
  return <Dialog open disablePointerDismissal onOpenChange={open => { if (!open && !busy) onClose() }}>
    <DialogContent className={className}>
      <div className="mb-5 flex items-start justify-between gap-4 border-b pb-4">
        <div>
          <DialogTitle className="text-lg font-semibold tracking-tight">{title}</DialogTitle>
          <DialogDescription className="mt-1 text-sm text-muted-foreground">{description}</DialogDescription>
        </div>
        <DialogClose render={<Button type="button" variant="ghost" size="icon-sm" aria-label="Close form" disabled={busy} />}>
          <X aria-hidden="true" />
        </DialogClose>
      </div>
      {children}
    </DialogContent>
  </Dialog>
}
