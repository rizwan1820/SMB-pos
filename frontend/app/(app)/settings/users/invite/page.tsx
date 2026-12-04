"use client"

import Link from "next/link"
import { useEffect, useState, type FormEvent } from "react"
import { useRouter } from "next/navigation"
import { sessionFetch } from "@/components/session-cache"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

type Role = { id: string; name: string; is_owner: boolean }
type Seats = { cap: number | null; active: number; pending: number; available: number }
type Business = { name: string }
const base = process.env.NEXT_PUBLIC_API_URL

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  if (!base) throw new Error("API URL is not configured")
  const response = await sessionFetch(`${base}${path}`, {
    ...init, credentials: "include", headers: { "Content-Type": "application/json", ...init?.headers },
  })
  if (!response.ok) throw new Error(response.status === 409 ? "No seat is available or this invitation already exists." :
    response.status === 403 ? "You are not authorized to invite employees." : "Invitation could not be completed; check its status before retrying.")
  return response.json()
}

export default function InviteEmployeePage() {
  const router = useRouter()
  const [roles, setRoles] = useState<Role[]>([])
  const [seats, setSeats] = useState<Seats | null>(null)
  const [business, setBusiness] = useState("")
  const [firstName, setFirstName] = useState("")
  const [lastName, setLastName] = useState("")
  const [email, setEmail] = useState("")
  const [phone, setPhone] = useState("")
  const [designation, setDesignation] = useState("")
  const [address, setAddress] = useState("")
  const [roleId, setRoleId] = useState("")
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    Promise.all([request<Role[]>("/roles"), request<Seats>("/users/seats"), request<Business>("/business/settings")])
      .then(([availableRoles, capacity, company]) => {
        if (!active) return
        setRoles(availableRoles); setSeats(capacity); setBusiness(company.name)
        setRoleId(availableRoles.find((role) => !role.is_owner)?.id ?? "")
      })
      .catch((reason) => { if (active) setError(reason instanceof Error ? reason.message : "Unable to load form") })
    return () => { active = false }
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || !seats?.available || !roleId) return
    setBusy(true); setError(null)
    try {
      await request("/users/invitations", { method: "POST", body: JSON.stringify({
        first_name: firstName, last_name: lastName, email, phone: phone || null,
        designation: designation || null, address: address || null, role_id: roleId,
      }) })
      router.push("/settings/users")
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Invitation could not be completed")
    } finally { setBusy(false) }
  }

  return <main className="space-y-5">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><h1 className="text-2xl font-semibold">Add User</h1><p className="text-sm text-muted-foreground">Company Setup / Users</p></div><Button variant="outline" render={<Link href="/settings/users" />}>Back to Users</Button></div>
    <Card><CardHeader><CardTitle>User information</CardTitle></CardHeader><CardContent>
      <p className="mb-5 text-sm text-muted-foreground">The employee receives an email invitation and sets their own password. One seat is reserved for 24 hours.</p>
      {error && <p role="alert" className="mb-5 rounded-lg border border-destructive/30 p-3 text-sm text-destructive">{error}</p>}
      <form onSubmit={(event) => void submit(event)} className="space-y-5">
        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-2"><Label htmlFor="first-name">First name *</Label><Input id="first-name" required maxLength={100} value={firstName} onChange={(event) => setFirstName(event.target.value)} /></div>
          <div className="space-y-2"><Label htmlFor="last-name">Last name *</Label><Input id="last-name" required maxLength={100} value={lastName} onChange={(event) => setLastName(event.target.value)} /></div>
          <div className="space-y-2"><Label htmlFor="invite-email">Email *</Label><Input id="invite-email" type="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></div>
          <div className="space-y-2"><Label htmlFor="invite-phone">Phone</Label><Input id="invite-phone" maxLength={50} value={phone} onChange={(event) => setPhone(event.target.value)} /></div>
          <div className="space-y-2"><Label htmlFor="invite-company">Company</Label><Input id="invite-company" value={business} readOnly /></div>
          <div className="space-y-2"><Label htmlFor="invite-designation">Designation</Label><Input id="invite-designation" maxLength={100} value={designation} onChange={(event) => setDesignation(event.target.value)} /></div>
          <div className="space-y-2"><Label htmlFor="invite-address">Address</Label><Input id="invite-address" maxLength={500} value={address} onChange={(event) => setAddress(event.target.value)} /></div>
          <div className="space-y-2"><Label htmlFor="invite-role">Role *</Label><select id="invite-role" required className="h-9 w-full rounded-md border bg-background px-2 text-sm" value={roleId} onChange={(event) => setRoleId(event.target.value)}><option value="">Select role</option>{roles.map((role) => <option key={role.id} value={role.id}>{role.name}{role.is_owner ? " (Owner)" : ""}</option>)}</select></div>
        </div>
        <p className="text-sm text-muted-foreground">Branch: current business head office · Seats available: {seats?.available ?? "—"}</p>
        <div className="flex justify-end gap-2 border-t pt-4"><Button variant="outline" render={<Link href="/settings/users" />}>Cancel</Button><Button type="submit" disabled={busy || !seats?.available || !roleId}>{busy ? "Sending…" : "Send invitation"}</Button></div>
      </form>
    </CardContent></Card>
  </main>
}
