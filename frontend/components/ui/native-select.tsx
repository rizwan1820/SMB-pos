"use client"

import type { ComponentProps } from "react"
import { cn } from "@/lib/utils"
import { useControlValidation } from "./field"

export function NativeSelect({ className, onInvalid, onChange, ...props }: ComponentProps<"select">) {
  const validation = useControlValidation<HTMLSelectElement>(props, onInvalid, onChange)
  return <>
    <select {...props} {...validation.controlProps} data-slot="select" className={cn("ui-control", className)} />
    {validation.errorElement}
  </>
}
