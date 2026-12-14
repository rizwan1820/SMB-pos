"use client"

import { useCallback } from "react"
import { useWorkspaceIdentity } from "@/components/workspace-identity"
import { formatMoney } from "@/lib/currency"

export function useMoneyFormatter() {
  const { currency } = useWorkspaceIdentity()

  return useCallback(
    (value: number | string | null | undefined) =>
      value == null ? "\u2014" : formatMoney(value, currency),
    [currency],
  )
}
