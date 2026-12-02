"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { usePathname, useRouter } from "next/navigation"
import { useQueryClient } from "@tanstack/react-query"
import { AppSidebar } from "@/components/ui/app-sidebar"
import { AppHeader } from "@/components/ui/app-header"
import { QueryProvider } from "@/components/query-provider"
import {
  actorScope,
  isSessionChangeStorageEvent,
  isSessionTransitionActive,
  retireCache,
  SESSION_CHANGE_EVENT,
} from "@/components/session-cache"

type AppUser = {
  id: string
  business_id: string
  role_id: string
  name: string
  is_platform_admin: boolean
}

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const pathname = usePathname()
  const rootCache = useQueryClient()
  const requestGeneration = useRef(0)
  const actorRef = useRef<AppUser | null>(null)
  const [user, setUser] = useState<AppUser | null>(null)
  const [scope, setScope] = useState<string | null>(null)
  const [revalidating, setRevalidating] = useState(false)

  const clearSession = useCallback(() => {
    requestGeneration.current++
    actorRef.current = null
    setUser(null)
    setScope(null)
    setRevalidating(false)
    void retireCache(rootCache)
  }, [rootCache])

  useEffect(() => {
    let active = true
    let inFlight: { request: number; controller: AbortController } | null = null
    const requestRef = requestGeneration
    const verify = async (hideCurrent: boolean) => {
      if (isSessionTransitionActive()) {
        inFlight?.controller.abort()
        inFlight = null
        clearSession()
        return
      }
      // Focus/visibility/timer bursts share only an in-flight check from this
      // generation. A session signal always retires it before starting another.
      if (hideCurrent) setRevalidating(true)
      if (inFlight?.request === requestGeneration.current) return
      const request = ++requestGeneration.current
      const controller = new AbortController()
      inFlight = { request, controller }
      try {
        const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/me`, {
          credentials: "include",
          cache: "no-store",
          signal: controller.signal,
        })
        if (!response.ok) throw new Error("Session unavailable")
        const actor: AppUser = await response.json()
        if (!active || request !== requestGeneration.current) return
        if (isSessionTransitionActive()) {
          clearSession()
          return
        }
        const verifiedScope = actorScope(actor)
        const previousScope = actorRef.current ? actorScope(actorRef.current) : null
        const changedActor = previousScope !== verifiedScope ||
          actorRef.current?.is_platform_admin !== actor.is_platform_admin
        if (previousScope && changedActor) {
          actorRef.current = null
          setUser(null)
          setScope(null)
          await retireCache(rootCache)
        }
        if (!active || request !== requestGeneration.current) return
        actorRef.current = actor
        setUser(actor)
        if (changedActor) {
          setScope(`${verifiedScope}:${request}`)
        }
        setRevalidating(false)
      } catch {
        if (active && request === requestGeneration.current) {
          clearSession()
          router.replace("/login")
        }
      } finally {
        if (inFlight?.request === request) inFlight = null
      }
    }
    void verify(true)
    const recheck = () => {
      if (document.visibilityState === "visible") void verify(true)
    }
    const sessionInvalidated = () => {
      inFlight?.controller.abort()
      inFlight = null
      clearSession()
      if (!isSessionTransitionActive()) void verify(true)
    }
    const storageChanged = (event: StorageEvent) => {
      if (isSessionChangeStorageEvent(event)) {
        sessionInvalidated()
      }
    }
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") void verify(false)
    }, 30_000)
    window.addEventListener("focus", recheck)
    document.addEventListener("visibilitychange", recheck)
    window.addEventListener(SESSION_CHANGE_EVENT, sessionInvalidated)
    window.addEventListener("storage", storageChanged)
    return () => {
      active = false
      inFlight?.controller.abort()
      requestRef.current++
      window.clearInterval(timer)
      window.removeEventListener("focus", recheck)
      document.removeEventListener("visibilitychange", recheck)
      window.removeEventListener(SESSION_CHANGE_EVENT, sessionInvalidated)
      window.removeEventListener("storage", storageChanged)
    }
  }, [clearSession, rootCache, router])

  useEffect(() => {
    if (!user) return
    if (user.is_platform_admin && !pathname.startsWith("/admin/")) {
      router.replace("/admin/businesses")
    } else if (!user.is_platform_admin && pathname.startsWith("/admin/")) {
      router.replace("/dashboard")
    }
  }, [pathname, router, user])

  if (!user || !scope) return <p>Verifying session...</p>
  if (user.is_platform_admin !== pathname.startsWith("/admin/")) return <p>Redirecting...</p>

  return (
    <>
      {revalidating && <p>Verifying session...</p>}
      <div hidden={revalidating} inert={revalidating} className={revalidating ? "hidden" : "flex min-h-screen"}>
        <AppSidebar isPlatformAdmin={user.is_platform_admin} />
        <div className="flex flex-1 flex-col">
          <AppHeader userName={user.name} onLogout={clearSession} />
          <main className="flex-1 bg-muted/30 p-6">
            <QueryProvider key={scope}>{children}</QueryProvider>
          </main>
        </div>
      </div>
    </>
  )
}
