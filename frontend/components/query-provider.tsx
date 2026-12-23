"use client"

import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { createContext, ReactNode, useContext, useEffect, useState } from "react"

import type { DashboardReport } from "@/app/(app)/reports/_lib/report-types"
import { currentSessionGeneration, subscribeSessionRetirement } from "@/components/session-cache"

export type VerifiedPermissionSeed = {
  actorId: string; businessId: string; roleId: string
  permissions: string[]; verifiedAt: number; generation: number
}

const DashboardAccess = createContext({ denied: false, deny: () => {} })
export function useDashboardAccess() { return useContext(DashboardAccess) }

export function QueryProvider({ children, initialDashboard, dashboardAllowed, initialPermissions }: {
  children: ReactNode; initialDashboard?: DashboardReport | null; dashboardAllowed?: boolean
  initialPermissions?: VerifiedPermissionSeed | null
}) {
  const [denied, setDenied] = useState(dashboardAllowed === false)
  const [queryClient] = useState(
    () => {
      const client = new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 60_000,
            gcTime: 5 * 60_000,
            refetchOnWindowFocus: false,
            retry: 1,
          },
        },
      })
      if (dashboardAllowed === true && initialDashboard) client.setQueryData(["dashboard", "today"], initialDashboard)
      if (initialPermissions?.generation === currentSessionGeneration()) {
        const seed = initialPermissions
        client.setQueryData(
          ["workspace-permissions", seed.actorId, seed.businessId, seed.roleId],
          seed.permissions,
          { updatedAt: seed.verifiedAt },
        )
      }
      return client
    }
  )

  useEffect(() => {
    if (denied) {
      void queryClient.cancelQueries({ queryKey: ["dashboard"] }).then(() => {
        queryClient.removeQueries({ queryKey: ["dashboard"] })
      })
    }
  }, [denied, queryClient])

  useEffect(() => subscribeSessionRetirement(() => {
    // cancelQueries cancels synchronously; clear immediately so permissions and
    // tenant data cannot survive retirement. Do not call retireCache here: it
    // emits another retirement. StrictMode cleanup only unsubscribes.
    void queryClient.cancelQueries()
    queryClient.clear()
  }), [queryClient])

  return (
    <QueryClientProvider client={queryClient}>
      <DashboardAccess.Provider value={{ denied, deny: () => setDenied(true) }}>
        {children}
      </DashboardAccess.Provider>
    </QueryClientProvider>
  )
}
