"use client"

import { User } from "lucide-react"
import { Button } from "@/components/ui/button"
import { useLogout } from "@/components/logout-boundary"

export function AppHeader({ userName, verifiedCookies }: { userName: string; verifiedCookies: string }) {
  const logout = useLogout()

  return (
    <header className="flex h-16 items-center justify-between border-b bg-card px-6">
      <div>
        <p className="text-sm text-muted-foreground">
          Business Workspace
        </p>
      </div>

      <div className="flex items-center gap-2">
        <User size={18} />

        <span className="text-sm font-medium">
          {userName}
        </span>

        <Button onClick={() => logout(verifiedCookies)}>
          Logout
        </Button>
      </div>
    </header>
  )
}
