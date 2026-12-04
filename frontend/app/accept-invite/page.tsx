"use client"

import Link from "next/link"
import { useEffect, useState, type FormEvent } from "react"
import { useRouter } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

type InviteTokens = { invitation_id: string; access_token?: string; refresh_token?: string }

export default function AcceptInvitePage() {
  const router = useRouter()
  const [tokens, setTokens] = useState<InviteTokens | null>(null)
  const [password, setPassword] = useState("")
  const [email, setEmail] = useState("")
  const [confirmation, setConfirmation] = useState("")
  const [recovery, setRecovery] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const url = new URL(window.location.href)
    const fragment = new URLSearchParams(url.hash.slice(1))
    const invitation_id = url.searchParams.get("invite")
    const access_token = fragment.get("access_token")
    const refresh_token = fragment.get("refresh_token")
    const type = fragment.get("type")
    window.history.replaceState(null, "", invitation_id ?
      `/accept-invite?invite=${encodeURIComponent(invitation_id)}` : "/accept-invite")
    queueMicrotask(() => {
      if (!invitation_id) {
        setError("This invitation link is missing or expired. Ask your administrator to check its status.")
      } else if (!access_token || !refresh_token || type !== "invite") {
        setTokens({ invitation_id })
        setRecovery(true)
        setError("Verify your invited email and password to finish. If you have not set a password, ask your administrator to review the invitation.")
      } else {
        setTokens({ invitation_id, access_token, refresh_token })
      }
    })
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!tokens || busy) return
    if (password !== confirmation) { setError("Passwords do not match."); return }
    setBusy(true); setError(null)
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/users/invitations/${recovery ? "complete" : "activate"}`, {
        method: "POST", cache: "no-store", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(recovery ? { invitation_id: tokens.invitation_id, email, password } :
          { ...tokens, password }),
      })
      if (!response.ok) {
        if ((response.status === 503 || response.status === 409) && !recovery) {
          setRecovery(true)
          throw new Error("Password setup is uncertain. Verify it with your email and password below; this will not repeat the password change.")
        }
        throw new Error("Invitation activation is unavailable. Ask your administrator to check its status and seat capacity.")
      }
      window.history.replaceState(null, "", "/accept-invite")
      setTokens(null); setPassword(""); setConfirmation(""); setEmail("")
      router.replace("/login")
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Invitation activation failed")
    } finally { setBusy(false) }
  }

  return <main className="flex min-h-screen items-center justify-center bg-muted px-4 py-10"><Card className="w-full max-w-md"><CardHeader><CardTitle>Set your password</CardTitle></CardHeader><CardContent className="space-y-4">
    <p className="text-sm text-muted-foreground">Finish your employee invitation, then sign in with your email and new password.</p>
    {error && <p role="alert" className="rounded-lg border border-destructive/30 p-3 text-sm text-destructive">{error}</p>}
    <form onSubmit={(event) => void submit(event)} className="space-y-4">
      <div className="space-y-2"><Label htmlFor="invite-email">Invited email</Label><Input id="invite-email" type="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></div>
      <div className="space-y-2"><Label htmlFor="new-password">New password</Label><Input id="new-password" type="password" required minLength={12} maxLength={128} autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} /></div>
      <div className="space-y-2"><Label htmlFor="confirm-password">Confirm password</Label><Input id="confirm-password" type="password" required minLength={12} maxLength={128} autoComplete="new-password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} /></div>
      <Button type="submit" className="w-full" disabled={!tokens || busy}>{busy ? "Finishing…" : recovery ? "Verify password and finish" : "Set password"}</Button>
    </form>
    <Button variant="outline" className="w-full" render={<Link href="/login" />}>Back to sign in</Button>
  </CardContent></Card></main>
}
