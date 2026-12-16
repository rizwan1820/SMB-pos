"use client"

import { createContext, useContext } from "react"

export const WorkspaceIdentity = createContext<{ id: string; business_id: string; role_id: string; currency: string; timezone: string } | null>(null)

export function useWorkspaceIdentity() {
  const identity = useContext(WorkspaceIdentity)
  if (!identity) throw new Error("Verified workspace required")
  return identity
}
