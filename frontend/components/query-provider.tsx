"use client"

import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { createContext, ReactNode, useContext, useEffect, useState } from "react"

import type { DashboardReport } from "@/app/(app)/reports/_lib/report-types"

const DashboardAccess = createContext({ denied: false, deny: () => {} })
export function useDashboardAccess() { return useContext(DashboardAccess) }

export function QueryProvider({ children, initialDashboard, dashboardAllowed }: {
  children: ReactNode; initialDashboard?: DashboardReport | null; dashboardAllowed?: boolean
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

  useEffect(() => () => {
    void queryClient.cancelQueries().then(() => queryClient.clear())
  }, [queryClient])

  return (
    <QueryClientProvider client={queryClient}>
      <DashboardAccess.Provider value={{ denied, deny: () => setDenied(true) }}>
        {children}
      </DashboardAccess.Provider>
    </QueryClientProvider>
  )
}
