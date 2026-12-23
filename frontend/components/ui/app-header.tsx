"use client"

import { User } from "lucide-react"
import { Button } from "@/components/ui/button"
import { useLogout } from "@/components/logout-boundary"

export function AppHeader({ userName, verifiedCookies }: { userName: string; verifiedCookies: string }) {
  const logout = useLogout()

  return (
    <header className="flex h-16 items-center justify-between min-w-0 gap-3 border-b bg-card pl-16 pr-4 lg:px-6">
      <div>
        <p className="hidden text-sm font-semibold text-muted-foreground sm:block">
          Business Workspace
        </p>
      </div>

      <div className="flex items-center gap-2">
        <User size={18} />

        <span className="max-w-32 truncate text-sm font-semibold sm:max-w-xs">
          {userName}
        </span>

        <Button onClick={() => logout(verifiedCookies)}>
          Logout
        </Button>
      </div>
    </header>
  )
}
