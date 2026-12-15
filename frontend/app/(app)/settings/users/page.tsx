"use client"

import { LoadingState } from "@/components/ui/skeleton"

import { Feedback } from "@/components/ui/feedback"

import { NativeSelect } from "@/components/ui/native-select"
import { Table } from "@/components/ui/table"

import { useRouter } from "next/navigation"
import { useEffect, useState } from "react"
import { CatalogPager } from "@/components/ui/catalog-pager"
import { SortableHeading } from "@/components/ui/sortable-heading"
import {
  DEFAULT_PAGE_SIZE,
  clampPage,
  type PageSize,
  type SortOrder,
  type PaginatedResponse,
} from "@/lib/pagination"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { sessionFetch, retireCache } from "@/components/session-cache"
import { useWorkspaceIdentity } from "@/components/workspace-identity"
import { Button, ButtonLink } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog"

type User = { id: string; name: string; email: string | null; designation: string | null; role_id: string; role: string | null; status: string; created_at: string }
type Role = { id: string; name: string; is_owner: boolean; permission_names: string[] }
type Access = { permissions: string[] }
type UsersPageResponse = PaginatedResponse<User> & Access
type UserSortField =
  | "name"
  | "email"
  | "designation"
  | "role"
  | "status"
  | "created_at"
type Invitation = { id: string; name: string; email: string; status: string; reserved_until: string }
type Seats = { cap: number | null; active: number; pending: number; available: number; invitations: Invitation[] }

const base = process.env.NEXT_PUBLIC_API_URL

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  if (!base) throw new Error("API URL is not configured")
  const response = await sessionFetch(`${base}${path}`, {
    ...init, credentials: "include", headers: { "Content-Type": "application/json", ...init?.headers },
  })
  if (!response.ok) throw new Error(response.status === 403 ? "Permission denied" : await response.text())
  return response.json()
}

export default function UsersPage() {
  const router = useRouter()
  const cache = useQueryClient()
  const { id: me, role_id: myRoleId } = useWorkspaceIdentity()
  const [search, setSearch] = useState("")
  const [page, setPage] = useState(0)
  const [pageSize, setPageSize] = useState<PageSize>(DEFAULT_PAGE_SIZE)
  const [debouncedSearch, setDebouncedSearch] = useState("")
  const [sortBy, setSortBy] = useState<UserSortField>("created_at")
  const [sortOrder, setSortOrder] = useState<SortOrder>("desc")
  const [busy, setBusy] = useState<string | null>(null)
  const [confirmUser, setConfirmUser] = useState<User | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  useEffect(() => {
    const value = search.trim()
    if (value === debouncedSearch) return

    const handle = window.setTimeout(() => {
      setPage(0)
      setDebouncedSearch(value)
    }, 250)

    return () => window.clearTimeout(handle)
  }, [search, debouncedSearch])

  function handleSort(field: UserSortField) {
    setPage(0)
    setSortOrder(
      field === sortBy && sortOrder === "asc" ? "desc" : "asc"
    )
    setSortBy(field)
  }

  function handlePageSize(size: PageSize) {
    setPage(0)
    setPageSize(size)
  }

  const usersQuery = useQuery({
    queryKey: ["company-users", me, myRoleId, {
      page,
      pageSize,
      search: debouncedSearch,
      sortBy,
      sortOrder,
    }],
    queryFn: async ({ signal }) => {
      const params = new URLSearchParams({
        limit: String(pageSize),
        offset: String(page * pageSize),
        include_total: "true",
        include_permissions: "true",
        search: debouncedSearch,
        sort_by: sortBy,
        sort_order: sortOrder,
      })

      const data = await request<UsersPageResponse>(
        `/users?${params}`, { signal }
      )

      if (
        !data ||
        !Array.isArray(data.items) ||
        data.items.length > data.limit ||
        !Array.isArray(data.permissions) ||
        !Number.isSafeInteger(data.total) ||
        data.total < 0 ||
        data.limit !== pageSize ||
        data.offset !== page * pageSize
      ) {
        throw new Error("Invalid users pagination response.")
      }

      return data
    },
    staleTime: 0,
    retry: false,
  })

  const users = usersQuery.isSuccess ? usersQuery.data.items : []
  const access = usersQuery.isSuccess ? usersQuery.data.permissions : []
  const total = usersQuery.isSuccess ? usersQuery.data.total : undefined
  const loading = usersQuery.isLoading

  const canAssign = access.includes("users.assign_role")
  const canDeactivate = access.includes("users.deactivate")
  const canInvite = access.includes("users.invite")
  const canReadRoles = access.includes("roles.read")

  const seatsQuery = useQuery({
    queryKey: ["company-user-seats", me, myRoleId],
    queryFn: ({ signal }) => request<Seats>("/users/seats", { signal }),
    retry: false,
  })

  const rolesQuery = useQuery({
    queryKey: ["company-user-roles", me, myRoleId],
    queryFn: ({ signal }) => request<Role[]>("/roles", { signal }),
    enabled: canReadRoles,
    retry: false,
  })

  const seats = usersQuery.isSuccess && !seatsQuery.isError
    ? seatsQuery.data ?? null
    : null

  const roles = canReadRoles && !rolesQuery.isError
    ? rolesQuery.data ?? []
    : []

  const actorIsOwner = roles.some(
    (role) => role.id === myRoleId && role.is_owner
  )

  const queryError = usersQuery.error ?? seatsQuery.error ??
    (canReadRoles ? rolesQuery.error : null)

  if (
    total !== undefined &&
    !usersQuery.isFetching &&
    !usersQuery.isPlaceholderData
  ) {
    const validPage = clampPage(page, total, pageSize)
    if (validPage !== page) setPage(validPage)
  }

  async function refreshUsers() {
    await Promise.all([
      cache.invalidateQueries({ queryKey: ["company-users"] }),
      cache.invalidateQueries({ queryKey: ["company-user-seats"] }),
      cache.invalidateQueries({ queryKey: ["company-user-roles"] }),
    ])
  }

  async function changeRole(user: User, roleId: string) {
    if (roleId === user.role_id) return
    setBusy(user.id); setError(null); setNotice(null)
    try {
      await request(`/users/${user.id}/role`, { method: "PATCH", body: JSON.stringify({ role_id: roleId }) })
      if (user.id === me) { await retireCache(cache); router.replace("/login"); return }
      await refreshUsers()
      setNotice("Role updated. The employee must sign in again.")
    } catch (err) { setError(err instanceof Error ? err.message : "Role update failed") }
    finally { setBusy(null) }
  }

  async function deactivate() {
    const user = confirmUser
    setConfirmUser(null)
    if (!user) return
    setBusy(user.id); setError(null); setNotice(null)
    try {
      await request(`/users/${user.id}/deactivate`, { method: "POST" })
      if (user.id === me) { await retireCache(cache); router.replace("/login"); return }
      await refreshUsers()
      setNotice("Employee deactivated. Existing application sessions are denied.")
    } catch (err) { setError(err instanceof Error ? err.message : "Deactivation failed") }
    finally { setBusy(null) }
  }

  return <main className="space-y-5">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div><h1 className="text-2xl font-semibold">Company Users</h1><p className="text-sm text-muted-foreground">Employees in this workspace</p></div>
      <div className="flex gap-2">{canInvite && seats?.available ? <ButtonLink href="/settings/users/invite">Add User</ButtonLink> : <Button disabled title={seats?.cap == null ? "Seat capacity is not configured" : "No available seats or invitation permission"}>Add User</Button>}<ButtonLink variant="outline" href="/settings/roles">Roles</ButtonLink></div>
    </div>
    <p className="text-sm text-muted-foreground">Seats: {seats?.cap == null ? "capacity not configured" : `${seats.active} active + ${seats.pending} pending of ${seats.cap}`}. Invitations reserve a seat for 24 hours.</p>
    {(error || queryError) && (
      <Feedback>
        {error ?? (queryError instanceof Error
          ? queryError.message
          : "Unable to load users")}
      </Feedback>
    )}
    {notice && <Feedback variant="success">{notice}</Feedback>}
    <Card><CardHeader><CardTitle>Users</CardTitle></CardHeader><CardContent className="space-y-4">
      <Input aria-label="Search all users" placeholder="Search users" value={search} onChange={(event) => setSearch(event.target.value)} />
      <div className="overflow-x-auto rounded-lg border"><Table className="w-full min-w-[900px] text-left text-sm"><thead className="border-b bg-muted/70 text-foreground"><tr>
        <SortableHeading
          active={sortBy === "name"}
          order={sortOrder}
          onSort={() => handleSort("name")}
        >Name</SortableHeading><SortableHeading
          active={sortBy === "email"}
          order={sortOrder}
          onSort={() => handleSort("email")}
        >Email</SortableHeading><SortableHeading
          active={sortBy === "designation"}
          order={sortOrder}
          onSort={() => handleSort("designation")}
        >Designation</SortableHeading><SortableHeading
          active={sortBy === "role"}
          order={sortOrder}
          onSort={() => handleSort("role")}
        >Role</SortableHeading><SortableHeading
          active={sortBy === "status"}
          order={sortOrder}
          onSort={() => handleSort("status")}
        >Status</SortableHeading><SortableHeading
          active={sortBy === "created_at"}
          order={sortOrder}
          onSort={() => handleSort("created_at")}
        >Created</SortableHeading><th className="px-4 py-3">Action</th>
      </tr></thead><tbody className="divide-y">
        {loading ? <tr><td colSpan={7} className="p-5"><LoadingState label="Loading users…" /></td></tr> : usersQuery.isError ? (
          <tr><td colSpan={7} className="p-5">
            <Button variant="outline"
              onClick={() => void usersQuery.refetch()}>
              Retry
            </Button>
          </td></tr>
        ) : users.length === 0 ? <tr><td colSpan={7} className="p-5">No users found.</td></tr> : users.map((user) => <tr key={user.id}>
          <td className="px-4 py-3 font-medium">{user.name}</td>
          <td className="px-4 py-3">{user.email ?? "—"}</td>
          <td className="px-4 py-3">{user.designation ?? "—"}</td>
          <td className="px-4 py-3">{canAssign && canReadRoles && roles.length > 0 && user.status === "active" ? <NativeSelect aria-label={`Role for ${user.name}`} value={user.role_id} disabled={busy === user.id || (!actorIsOwner && (user.id === me || roles.some((role) => role.id === user.role_id && role.is_owner)))} onChange={(event) => void changeRole(user, event.target.value)}>{roles.map((role) => <option key={role.id} value={role.id} disabled={role.is_owner && !actorIsOwner}>{role.name}</option>)}</NativeSelect> : user.role ?? "—"}</td>
          <td className="px-4 py-3 capitalize">{user.status}</td><td className="px-4 py-3">{new Date(user.created_at).toLocaleDateString()}</td>
          <td className="px-4 py-3"><Button size="sm" variant="outline" disabled={!canDeactivate || user.status !== "active" || busy === user.id} onClick={() => setConfirmUser(user)}>Deactivate</Button></td>
        </tr>)}</tbody></Table></div>

      {total !== undefined && !usersQuery.isError ? (
        <CatalogPager
          page={page}
          pageSize={pageSize}
          total={total ?? 0}
          loading={usersQuery.isFetching}
          onPage={setPage}
          onPageSize={handlePageSize}
        />
      ) : null}

      {seats?.invitations && seats.invitations.length > 0 && <div className="space-y-2"><h2 className="font-semibold">Pending invitations</h2><div className="divide-y rounded-lg border">{seats.invitations.map((invite) => <div key={invite.id} className="flex flex-wrap items-center justify-between gap-2 p-3 text-sm"><span>{invite.name} · {invite.email}</span><span className="capitalize">{invite.status.replaceAll("_", " ")}</span><span>Reserved until {new Date(invite.reserved_until).toLocaleString()}</span>{canInvite && ["dispatching", "needs_reconciliation"].includes(invite.status) && <Button size="sm" variant="outline" onClick={async () => { try { await request(`/users/invitations/${invite.id}/reconcile`, { method: "POST" }); await refreshUsers() } catch (err) { setError(err instanceof Error ? err.message : "Reconciliation failed") } }}>Reconcile</Button>}</div>)}</div></div>}

    </CardContent></Card>
    <AlertDialog open={confirmUser !== null} onOpenChange={(open) => { if (!open) setConfirmUser(null) }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>Deactivate employee?</AlertDialogTitle><AlertDialogDescription>Access for {confirmUser?.name} will stop. Historical activity remains attributed to this employee.</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>Cancel</AlertDialogCancel><AlertDialogAction onClick={() => void deactivate()}>Deactivate</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </main>
}
