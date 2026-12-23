"use client"

import { useQuery, useQueryClient } from "@tanstack/react-query"
import { currentSessionGeneration } from "@/components/session-cache"
import { useWorkspaceIdentity } from "@/components/workspace-identity"
import { getSupplierPermissions } from "./supplier-api"

export function resolveSupplierPermissions(
  permissions: readonly string[],
  verified: boolean,
) {
  const grants = new Set(verified ? permissions : [])

  return {
    canRead: grants.has("suppliers.read"),
    canCreate: grants.has("suppliers.create"),
    canUpdate: grants.has("suppliers.update"),
    canArchive: grants.has("suppliers.archive"),
    canReactivate: grants.has("suppliers.reactivate"),
    canManageCategories: grants.has("suppliers.category.manage"),
  }
}

export function useSupplierPermissions() {
  const identity = useWorkspaceIdentity()
  const queryClient = useQueryClient()
  const generation = currentSessionGeneration()

  function canDispatchMutation(...required: string[]) {
    if (generation !== currentSessionGeneration()) return false

    const state = queryClient.getQueryState<readonly string[]>([
      "workspace-permissions",
      identity.id,
      identity.business_id,
      identity.role_id,
    ])

    return Boolean(
      state &&
      state.status === "success" &&
      state.fetchStatus === "idle" &&
      Array.isArray(state.data) &&
      required.every(permission => state.data?.includes(permission))
    )
  }

  const query = useQuery({
    queryKey: [
      "workspace-permissions",
      identity.id,
      identity.business_id,
      identity.role_id,
    ],
    queryFn: ({ signal }) => getSupplierPermissions(signal),
    staleTime: 30_000,
    refetchOnMount: true,
    refetchOnWindowFocus: true,
    refetchOnReconnect: true,
    retry: false,
  })

  // A background refresh does not revoke previously verified grants.
  // Initial loading and verification failures remain fail-closed.
  const verified =
    query.isSuccess &&
    !query.isError &&
    !query.isPlaceholderData &&
    Array.isArray(query.data)

  return {
    ...resolveSupplierPermissions(query.data ?? [], verified),
    verified,
isLoading: !verified && query.isFetching,
    isRefreshing: verified && query.isFetching,
    canDispatchMutation,
    mutationsReady:
      verified &&
      !query.isFetching &&
      !query.isError &&
      query.fetchStatus === "idle",
isError:
  query.isError ||
  (!verified && query.fetchStatus !== "fetching"),
      refetch: query.refetch,
  }
}
