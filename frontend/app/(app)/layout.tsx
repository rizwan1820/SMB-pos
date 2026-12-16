"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { usePathname, useRouter } from "next/navigation"
import { useQueryClient } from "@tanstack/react-query"
import { AppSidebar } from "@/components/ui/app-sidebar"
import { AppHeader } from "@/components/ui/app-header"
import { QueryProvider } from "@/components/query-provider"
import { WorkspaceIdentity } from "@/components/workspace-identity"
import {
  actorScope,
  cookieGeneration,
  isSessionChangeStorageEvent,
  isSessionTransitionActive,
  retireCache,
  SESSION_CHANGE_EVENT,
} from "@/components/session-cache"

import type { DashboardReport } from "@/app/(app)/reports/_lib/report-types"

type AppUser = {
  id: string
  business_id: string
  role_id: string
  currency: string
  timezone: string
  name: string
  is_platform_admin: boolean
}

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const pathname = usePathname()
  const initialPath = useRef(pathname)
  const [initialDashboard, setInitialDashboard] = useState<DashboardReport | null>(null)
  const [dashboardAllowed, setDashboardAllowed] = useState<boolean | undefined>(undefined)
  const rootCache = useQueryClient()
  const requestGeneration = useRef(0)
  const actorRef = useRef<AppUser | null>(null)
  const [user, setUser] = useState<AppUser | null>(null)
  const [verifiedCookies, setVerifiedCookies] = useState("")
  const [scope, setScope] = useState<string | null>(null)

  const clearSession = useCallback(() => {
    requestGeneration.current++
    actorRef.current = null
    setInitialDashboard(null)
    setDashboardAllowed(undefined)
    setUser(null)
    setScope(null)
    void retireCache(rootCache)
  }, [rootCache])

  useEffect(() => {
    let active = true
    let inFlight: { request: number; controller: AbortController } | null = null
    const requestRef = requestGeneration
    const verify = async (initial = false) => {
      if (isSessionTransitionActive()) {
        inFlight?.controller.abort()
        inFlight = null
        clearSession()
        return
      }
      // Focus/visibility/timer bursts share only an in-flight check from this
      // generation. A session signal always retires it before starting another.
      if (inFlight?.request === requestGeneration.current) return
      const request = ++requestGeneration.current
      const controller = new AbortController()
      inFlight = { request, controller }
      try {
        const cookies = cookieGeneration()
        let bootstrap = initial && initialPath.current === "/dashboard"
        const options = { credentials: "include", cache: "no-store", signal: controller.signal } as const
        const api = process.env.NEXT_PUBLIC_API_URL
        let response = await fetch(`${api}${bootstrap ? "/workspace/bootstrap" : "/me"}`, options)
        if (bootstrap && response.status >= 500) {
          // A report outage must not prevent an independently verified workspace from opening.
          bootstrap = false
          response = await fetch(`${api}/me`, options)
        }
        if (!response.ok) throw new Error("Session unavailable")
        const payload = await response.json()
        const actor: AppUser = bootstrap ? payload.actor : payload
        if (!active || request !== requestGeneration.current) return
        if (isSessionTransitionActive() || cookies !== cookieGeneration()) {
          clearSession()
          return
        }
        if (typeof actor.timezone !== "string" || !actor.timezone.trim()) {
          throw new Error("Business timezone unavailable")
        }
        new Intl.DateTimeFormat("en-US", { timeZone: actor.timezone })
        const verifiedScope = actorScope(actor)
        const previousScope = actorRef.current ? actorScope(actorRef.current) : null
        const changedActor = previousScope !== verifiedScope ||
          actorRef.current?.is_platform_admin !== actor.is_platform_admin
        const timezoneChanged = Boolean(previousScope) &&
          actorRef.current?.timezone !== actor.timezone
        const changedWorkspace = changedActor || timezoneChanged
        if (previousScope && changedWorkspace) {
          actorRef.current = null
          setUser(null)
          setScope(null)
          await retireCache(rootCache)
        }
        if (!active || request !== requestGeneration.current) return
        const nameChanged = actorRef.current?.name !== actor.name
        const currencyChanged = actorRef.current?.currency !== actor.currency
        setVerifiedCookies(cookies)
        actorRef.current = actor
        if (changedWorkspace || nameChanged || currencyChanged) setUser(actor)
        if (changedWorkspace) {
          const allowed = bootstrap && !actor.is_platform_admin && payload.dashboard_allowed === true
          setInitialDashboard(allowed ? payload.dashboard : null)
          setDashboardAllowed(bootstrap ? allowed : undefined)
          setScope(`${verifiedScope}:${request}`)
        }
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
      if (document.visibilityState === "visible") void verify()
    }
    const sessionInvalidated = () => {
      inFlight?.controller.abort()
      inFlight = null
      clearSession()
      if (!isSessionTransitionActive()) void verify()
    }
    const storageChanged = (event: StorageEvent) => {
      if (isSessionChangeStorageEvent(event)) {
        sessionInvalidated()
      }
    }
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") void verify()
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
    <div className="flex min-h-screen">
      <AppSidebar isPlatformAdmin={user.is_platform_admin} />
      <div className="flex min-w-0 flex-1 flex-col">
        <AppHeader userName={user.name} verifiedCookies={verifiedCookies} />
        <main className="min-w-0 flex-1 bg-background p-4 lg:p-6">
          <WorkspaceIdentity.Provider value={user}>
            <QueryProvider key={scope} initialDashboard={initialDashboard} dashboardAllowed={dashboardAllowed}>{children}</QueryProvider>
          </WorkspaceIdentity.Provider>
        </main>
      </div>
    </div>
  )
}
