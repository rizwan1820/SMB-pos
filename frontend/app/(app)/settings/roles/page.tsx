"use client"

import { LoadingState } from "@/components/ui/skeleton"
import { Feedback } from "@/components/ui/feedback"

import { FormEvent, useEffect, useState } from "react"
import { sessionFetch } from "@/components/session-cache"
import { useWorkspaceIdentity } from "@/components/workspace-identity"
import { Button, ButtonLink } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

type Role = { id: string; name: string; is_owner: boolean; permission_names: string[] }
type Catalog = { available: string[]; grantable: string[] }
const base = process.env.NEXT_PUBLIC_API_URL
const labels: Record<string, string> = {
  "pos.checkout": "Post checkout sales",
  "report.dashboard": "View dashboard reports",
  "products.create": "Create products",
  "products.update": "Update products",
  "users.read": "View users", "roles.read": "View roles", "roles.manage": "Manage custom roles",
  "users.invite": "Invite employees",
  "users.assign_role": "Assign employee roles", "users.deactivate": "Deactivate employees",
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  if (!base) throw new Error("API URL is not configured")
  const response = await sessionFetch(`${base}${path}`, {
    ...init, credentials: "include", headers: { "Content-Type": "application/json", ...init?.headers },
  })
  if (!response.ok) throw new Error(response.status === 403 ? "Permission denied" : await response.text())
  return response.json()
}

export default function RolesPage() {
  const [roles, setRoles] = useState<Role[]>([])
  const [catalog, setCatalog] = useState<Catalog>({ available: [], grantable: [] })
  const { role_id: actorRoleId } = useWorkspaceIdentity()
  const [selected, setSelected] = useState<string>("new")
  const [name, setName] = useState("")
  const [grants, setGrants] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const current = roles.find((role) => role.id === selected)
  const actorIsOwner = roles.some((role) => role.id === actorRoleId && role.is_owner)
  const canManage = catalog.grantable.includes("roles.manage")
  const protectedRole = Boolean(current?.is_owner || (!actorIsOwner && selected === actorRoleId))
  const canEdit = canManage && !protectedRole

  async function reload() { setRoles(await request<Role[]>("/roles")) }
  useEffect(() => {
    let active = true
    Promise.all([request<Role[]>("/roles"), request<Catalog>("/roles/permissions")])
      .then(([items, permissions]) => { if (active) { setRoles(items); setCatalog(permissions) } })
      .catch((err) => { if (active) setError(err instanceof Error ? err.message : "Unable to load roles") })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  function selectRole(role: Role | null) {
    setSelected(role?.id ?? "new")
    setName(role?.name ?? "")
    setGrants(role?.permission_names ?? [])
    setError(null); setNotice(null)
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!canEdit || saving) return
    setSaving(true); setError(null); setNotice(null)
    try {
      const payload = JSON.stringify({ name: name.trim(), permission_names: grants,
        ...(current ? { expected_name: current.name, expected_permission_names: current.permission_names } : {}) })
      const role = await request<Role>(selected === "new" ? "/roles" : `/roles/${selected}`,
        { method: selected === "new" ? "POST" : "PUT", body: payload })
      await reload(); selectRole(role)
      setNotice("Role saved. Employees with changed permissions must sign in again.")
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to save role") }
    finally { setSaving(false) }
  }

  return <main className="space-y-5">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><h1 className="text-2xl font-semibold">Roles & Permissions</h1><p className="text-sm text-muted-foreground">Company Setup</p></div><ButtonLink variant="outline" href="/settings/users">Back to Users</ButtonLink></div>
    {error && <Feedback>{error}</Feedback>}
    {notice && <Feedback variant="success">{notice}</Feedback>}
    <div className="grid gap-4 lg:grid-cols-[260px_minmax(0,1fr)]">
      <Card><CardHeader><CardTitle>Company roles</CardTitle></CardHeader><CardContent className="space-y-2">
        {loading ? <LoadingState label="Loading roles…" /> : <><Button variant={selected === "new" ? "default" : "outline"} className="w-full justify-start" onClick={() => selectRole(null)} disabled={!canManage}>Add role</Button>{roles.map((role) => <Button key={role.id} variant={selected === role.id ? "default" : "outline"} className="w-full justify-start" onClick={() => selectRole(role)}>{role.name}{role.is_owner ? " · protected" : ""}</Button>)}</>}
      </CardContent></Card>
      <Card><CardHeader><CardTitle>{selected === "new" ? "Add role" : `Edit ${current?.name ?? "role"}`}</CardTitle></CardHeader><CardContent>
        <form onSubmit={(event) => void save(event)} className="space-y-5">
          <div className="space-y-2"><Label htmlFor="role-name">Name</Label><Input id="role-name" value={name} maxLength={100} required disabled={!canEdit} onChange={(event) => setName(event.target.value)} /></div>
          <fieldset disabled={!canEdit} className="space-y-3"><legend className="text-sm font-semibold">Employee and operational permissions</legend><p className="text-xs text-muted-foreground">Only implemented permissions are shown. You can grant only permissions you hold.</p>
            {catalog.available.map((permission) => <label key={permission} className="flex items-center gap-3 rounded-md border p-3 text-sm"><input type="checkbox" checked={grants.includes(permission)} disabled={!catalog.grantable.includes(permission)} onChange={(event) => setGrants((current) => event.target.checked ? [...current, permission] : current.filter((item) => item !== permission))} /><span>{labels[permission] ?? permission}</span></label>)}
          </fieldset>
          {protectedRole && <p className="text-sm text-muted-foreground">This role is protected from editing by your account.</p>}
          <div className="flex justify-end"><Button type="submit" disabled={!canEdit || saving}>{saving ? "Saving…" : "Save role"}</Button></div>
        </form>
      </CardContent></Card>
    </div>
  </main>
}
