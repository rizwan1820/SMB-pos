"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { useState } from "react"
import { LayoutDashboard, Package, Boxes, Users, Truck, ShoppingCart, ReceiptText,
  FileText, RotateCcw, BarChart3, Settings, Building2, Menu, X } from "lucide-react"
import { Button } from "./button"
import { Dialog, DialogTrigger, DialogContent, DialogTitle, DialogClose } from "./dialog"

const tenantRoutes = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/products", label: "Products", icon: Package },
  { href: "/pos", label: "POS", icon: ShoppingCart },
  { href: "/orders", label: "Orders", icon: ReceiptText },
  { href: "/invoices", label: "Invoices", icon: FileText },
  { href: "/returns", label: "Returns", icon: RotateCcw },
  { href: "/reports", label: "Reports", icon: BarChart3 },
  { href: "/inventory", label: "Inventory", icon: Boxes },
  { href: "/customers", label: "Customers", icon: Users },
  { href: "/suppliers", label: "Suppliers", icon: Truck },
  { href: "/settings", label: "Settings", icon: Settings },
  { href: "/settings/users", label: "Users", icon: Users },
  { href: "/settings/roles", label: "Roles", icon: Users },
]
const platformRoutes = [{ href: "/admin/businesses", label: "Businesses", icon: Building2 }]

export function AppSidebar({ isPlatformAdmin = false }: { isPlatformAdmin?: boolean }) {
  const pathname = usePathname()
  const [open, setOpen] = useState(false)
  const routes = isPlatformAdmin ? platformRoutes : tenantRoutes
  const active = routes.filter(({ href }) => pathname === href || pathname.startsWith(`${href}/`))
    .sort((a, b) => b.href.length - a.href.length)[0]?.href
  const navigation = <nav aria-label="Main navigation" className="flex flex-col gap-1">
    {routes.map(({ href, label, icon: Icon }) => <Link key={href} href={href}
      onClick={() => setOpen(false)} aria-current={active === href ? "page" : undefined}
      className={`flex min-h-10 items-center gap-3 rounded-lg border-l-2 px-3 py-2 text-sm font-medium cursor-pointer transition-colors duration-200 ease-out focus-visible:outline-2 focus-visible:outline-ring ${active === href
        ? "border-sidebar-primary bg-sidebar-accent font-semibold text-sidebar-accent-foreground"
        : "border-transparent text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"}`}>
      <Icon className="size-[18px] shrink-0" aria-hidden="true" />{label}
    </Link>)}
  </nav>
  return <>
    <aside className="hidden min-h-screen w-64 shrink-0 flex-col border-r border-sidebar-border bg-sidebar p-4 text-sidebar-foreground lg:flex">
      <div className="mb-6 px-3 py-2"><h2 className="text-xl font-bold">SMB POS</h2><p className="text-xs text-muted-foreground">Business Management</p></div>
      {navigation}
    </aside>
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button variant="outline" size="icon" className="fixed left-4 top-3.5 z-40 lg:hidden" aria-label="Open navigation" />}>
        <Menu aria-hidden="true" />
      </DialogTrigger>
      <DialogContent className="left-0 top-0 h-dvh max-h-dvh w-72 max-w-[calc(100%-2rem)] translate-x-0 translate-y-0 rounded-none p-4">
        <div className="mb-5 flex items-center justify-between gap-3">
          <DialogTitle className="text-lg font-bold">SMB POS</DialogTitle>
          <DialogClose render={<Button variant="ghost" size="icon" aria-label="Close navigation" />}><X aria-hidden="true" /></DialogClose>
        </div>
        {navigation}
      </DialogContent>
    </Dialog>
  </>
}
