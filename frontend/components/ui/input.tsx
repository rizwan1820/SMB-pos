"use client"

import * as React from "react"
import { Input as InputPrimitive } from "@base-ui/react/input"

import { cn } from "@/lib/utils"
import { useControlValidation } from "./field"

function Input({ className, type, onInvalid, onChange, ...props }: React.ComponentProps<"input">) {
  const validation = useControlValidation<HTMLInputElement>(props, onInvalid, onChange)
  return (
    <>
    <InputPrimitive
      type={type}
      data-slot="input"
      className={cn(
        "ui-control file:border-0 file:bg-transparent file:font-medium",
        className
      )}
      {...props}
      {...validation.controlProps}
    />
    {validation.errorElement}
    </>
  )
}

export { Input }
