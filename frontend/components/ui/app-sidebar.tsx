"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import {
  LayoutDashboard,
  Package,
  Boxes,
  Users,
  Truck,
  ShoppingCart,
  ReceiptText,
  FileText,
  RotateCcw,
  BarChart3,
  Settings,
  Building2,
} from "lucide-react"

export function AppSidebar({
  isPlatformAdmin = false,
}: {
  isPlatformAdmin?: boolean
}) {
  const pathname = usePathname()
  const routes = isPlatformAdmin
    ? ["/admin/businesses"]
    : ["/dashboard", "/products", "/pos", "/orders", "/invoices", "/returns", "/reports", "/inventory", "/customers", "/suppliers", "/settings", "/settings/users", "/settings/roles"]
  const activeRoute = routes.filter((route) => pathname === route || pathname.startsWith(`${route}/`))
    .sort((a, b) => b.length - a.length)[0]
  const navigationClass = (route: string) =>
    `flex items-center gap-3 rounded-md border-l-2 px-3 py-2 text-sm transition-colors focus-visible:outline-2 focus-visible:outline-ring ${activeRoute === route
      ? "border-sidebar-primary bg-sidebar-accent font-semibold text-sidebar-accent-foreground"
      : "border-transparent text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"}`
  return (
    <aside className="flex min-h-screen w-64 flex-col border-r border-sidebar-border bg-sidebar p-4 text-sidebar-foreground">
      <div className="mb-8">
        <h2 className="text-xl font-semibold">SMB POS</h2>
        <p className="text-sm text-muted-foreground">
          Business Management
        </p>
      </div>

      <nav className="flex flex-col gap-1">
        {isPlatformAdmin ? (
          <Link
            href="/admin/businesses"
            className={navigationClass("/admin/businesses")}
            aria-current={activeRoute === "/admin/businesses" ? "page" : undefined}
          >
            <Building2 size={18} />
            Businesses
          </Link>
        ) : (
          <>
        <Link
          href="/dashboard"
          className={navigationClass("/dashboard")}
        >
          <LayoutDashboard size={18} />
          Dashboard
        </Link>

        <Link
          href="/products"
          className={navigationClass("/products")}
        >
          <Package size={18} />
          Products
        </Link>

        <Link
          href="/pos"
          className={navigationClass("/pos")}
        >
          <ShoppingCart size={18} />
          POS
        </Link>

        <Link
          href="/orders"
          className={navigationClass("/orders")}
        >
          <ReceiptText size={18} />
          Orders
        </Link>

        <Link
          href="/invoices"
          className={navigationClass("/invoices")}
        >
          <FileText size={18} />
          Invoices
        </Link>

        <Link
          href="/returns"
          className={navigationClass("/returns")}
        >
          <RotateCcw size={18} />
          Returns
        </Link>

        <Link
          href="/reports"
          className={navigationClass("/reports")}
        >
          <BarChart3 size={18} />
          Reports
        </Link>

        <Link
          href="/inventory"
          className={navigationClass("/inventory")}
        >
          <Boxes size={18} />
          Inventory
        </Link>

        <Link
          href="/customers"
          className={navigationClass("/customers")}
        >
          <Users size={18} />
          Customers
        </Link>

        <Link
          href="/suppliers"
          className={navigationClass("/suppliers")}
        >
          <Truck size={18} />
          Suppliers
        </Link>

        <Link
          href="/settings"
          className={navigationClass("/settings")}
        >
          <Settings size={18} />
          Settings
        </Link>

        <Link
          href="/settings/users"
          className={navigationClass("/settings/users")}
        >
          <Users size={18} />
          Users
        </Link>

        <Link
          href="/settings/roles"
          className={navigationClass("/settings/roles")}
        >
          <Users size={18} />
          Roles
        </Link>

          </>
        )}
      </nav>
    </aside>
  )
}
