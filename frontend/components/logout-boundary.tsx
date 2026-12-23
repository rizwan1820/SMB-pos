"use client"

import { createContext, useContext, useRef, useState, useSyncExternalStore } from "react"
import { Button } from "./ui/button"
import { notifySessionChange, cookieGeneration, isSessionTransitionActive, withSessionCookieLock, PENDING_LOGOUT_KEY as key } from "./session-cache"

const eventName = "smb-pos:logout-state"
const LogoutAction = createContext<((verifiedCookies: string) => void) | null>(null)
let localIntent = ""

function intent() {
  try { return window.localStorage.getItem(key) || localIntent }
  catch { return localIntent }
}

function setIntent(value: string) {
  localIntent = value
  try {
    if (value) window.localStorage.setItem(key, value)
    else window.localStorage.removeItem(key)
  } catch { /* Same-tab retirement is still required when storage is unavailable. */ }
  window.dispatchEvent(new Event(eventName))
}

function subscribe(update: () => void) {
  const changed = (event: StorageEvent) => {
    if (event.key === key || event.key === null) {
      localIntent = ""
      update()
    }
  }
  window.addEventListener("storage", changed)
  window.addEventListener(eventName, update)
  return () => {
    window.removeEventListener("storage", changed)
    window.removeEventListener(eventName, update)
  }
}

export function useLogout() {
  const action = useContext(LogoutAction)
  if (!action) throw new Error("Logout boundary required")
  return action
}

export function LogoutBoundary({ children }: { children: React.ReactNode }) {
  const pending = useSyncExternalStore(subscribe, intent, () => "")
  const sending = useRef(false)
  const [busy, setBusy] = useState(false)
  const [leaving, setLeaving] = useState(false)
  const [error, setError] = useState("")

  function leave() {
    setLeaving(true)
    setIntent("")
    notifySessionChange()
    window.location.replace("/login")
  }

  async function submit(id: string) {
    if (sending.current) return
    sending.current = true
    setBusy(true)
    setError("")
    async function send() {
      if (intent() !== id) return
      if (id.split(":")[1] !== cookieGeneration()) {
        setError("The browser session changed. The previous sign-out could not be confirmed.")
        return
      }
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/logout`, {
        method: "POST", credentials: "include", cache: "no-store", signal: AbortSignal.timeout(30_000),
      })
      if (intent() !== id) return
      if (id.split(":")[1] !== cookieGeneration()) {
        setError("The browser session changed. The previous sign-out could not be confirmed.")
        return
      }
      if (response.status === 200) {
        const confirmation: unknown = await response.json()
        // Body decoding is asynchronous: do not apply an obsolete confirmation.
        if (intent() !== id) return
        if (id.split(":")[1] !== cookieGeneration()) {
          setError("The browser session changed. The previous sign-out could not be confirmed.")
          return
        }
        if (confirmation !== null && typeof confirmation === "object" &&
            !Array.isArray(confirmation) && Object.keys(confirmation).length === 1 &&
            "message" in confirmation && confirmation.message === "Logged out successfully") {
          leave()
          return
        }
      }
      setError(response.status === 401 ?
        "The server could not confirm revocation with these cookies. Retry here. If the credentials remain invalid, sign in using a separate browser profile and keep this profile available for recovery." :
        "Server sign-out could not be confirmed.")
    }
    try {
      await withSessionCookieLock(send)
    } catch {
      setError(navigator.locks ? "Server sign-out could not be confirmed. Check your connection and retry." :
        "Server sign-out is unconfirmed. Retry in this profile over HTTPS or localhost with a browser that supports Web Locks.")
    } finally {
      sending.current = false
      setBusy(false)
    }
  }

  function start(verifiedCookies: string) {
    // An older workspace must never sign out a login already changing the cookies.
    if (!intent() && (isSessionTransitionActive() || verifiedCookies !== cookieGeneration())) { notifySessionChange(); return }
    const id = intent() || `${crypto.randomUUID()}:${verifiedCookies}`
    setIntent(id)
    notifySessionChange()
    void submit(id)
  }

  if (pending || leaving) return <main className="mx-auto max-w-md space-y-4 p-6">
    <h1 className="text-xl font-semibold">Signing out</h1>
    <p role="status">{error || (busy || leaving ? "Closing your workspace..." : "Sign-out is pending.")}</p>
    {!busy && !leaving && <Button onClick={() => void submit(pending)}>Retry sign-out</Button>}
    {!leaving && <p>If this profile cannot confirm sign-out, keep it quarantined for recovery and use a separate browser profile to sign in.</p>}
  </main>
  return <LogoutAction.Provider value={start}>{children}</LogoutAction.Provider>
}
