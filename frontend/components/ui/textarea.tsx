"use client"

import type { ComponentProps } from "react"
import { cn } from "@/lib/utils"
import { useControlValidation } from "./field"

export function Textarea({ className, onInvalid, onChange, ...props }: ComponentProps<"textarea">) {
  const validation = useControlValidation<HTMLTextAreaElement>(props, onInvalid, onChange)
  return <>
    <textarea {...props} {...validation.controlProps} data-slot="textarea"
      className={cn("ui-control min-h-24 resize-y py-2", className)} />
    {validation.errorElement}
  </>
}
