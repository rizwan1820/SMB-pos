// DevTools Sources snippet for the guarded localhost production build.
// Start on /login. Optionally call posTimingRunAfterLogin() before signing in
// to visit Products and Customers automatically and sign out of this test session.
// Keep the console log across navigation. No bodies, headers or query strings are read.
(() => {
  if (location.origin !== "http://localhost:3000" || location.pathname !== "/login") {
    throw new Error("Start at http://localhost:3000/login on the guarded test build.")
  }
  if (window.__posTimingStop) window.__posTimingStop()
  const paths = new Set(["/login", "/me", "/me/permissions", "/reports/dashboard", "/workspace/bootstrap",
    "/products", "/customers", "/categories", "/settings", "/users", "/roles", "/users/seats", "/logout"])
  let start
  let action
  let actionStart
  let frame
  let checking = false
  let drive = false
  const seen = new Set()
  const log = (event, fields) => console.log("POS timing", JSON.stringify({ event, ...fields }))
  function resources() {
    if (start === undefined) return
    for (const entry of performance.getEntriesByType("resource")) {
      const url = new URL(entry.name)
      if (entry.startTime < start || url.origin !== "http://localhost:8000" || !paths.has(url.pathname)) continue
      const id = entry.startTime + ":" + url.pathname
      if (seen.has(id)) continue
      seen.add(id)
      log("api", { path: url.pathname, startMs: Math.round(entry.startTime - start),
        endMs: Math.round(entry.responseEnd - start), durationMs: Math.round(entry.duration),
        status: entry.responseStatus || "unavailable" })
    }
  }
  function mark(name) {
    action = name
    actionStart = performance.now()
    if (start === undefined) start = actionStart
    log("action", { name, offsetMs: Math.round(actionStart - start) })
    check()
  }
  function ready() {
    if (action === "logout") return !document.querySelector("header button") &&
      !document.querySelector("aside a[href='/products']")
    if (location.pathname !== "/" + action) return false
    const node = action === "dashboard" ? document.querySelector("main p.text-2xl.tabular-nums") :
      document.querySelector("main tbody tr td:not([colspan])")
    if (!node || document.querySelector(".border-destructive\\/30")) return false
    const box = node.getBoundingClientRect()
    return box.width > 0 && box.height > 0 && box.top < innerHeight && box.bottom > 0
  }
  function check() {
    if (!action || checking) return
    checking = true
    frame = requestAnimationFrame(() => {
      frame = requestAnimationFrame(() => {
        checking = false
        resources()
        if (!action || !ready()) return
        log("visible", { name: action, elapsedMs: Math.round(performance.now() - actionStart) })
        const finished = action
        action = undefined
        if (drive) {
          const next = finished === "dashboard" ? document.querySelector("aside a[href='/products']") :
            finished === "products" ? document.querySelector("aside a[href='/customers']") :
            finished === "customers" ? Array.from(document.querySelectorAll("header button"))
              .find(button => button.textContent.trim() === "Logout") : null
          next?.click()
        }
      })
    })
  }
  const submit = () => { if (location.pathname === "/login") mark("dashboard") }
  const click = event => {
    if (!(event.target instanceof Element)) return
    const link = event.target.closest("a")
    if (link && ["/products", "/customers"].includes(link.pathname)) mark(link.pathname.slice(1))
    if (event.target.closest("button")?.textContent.trim() === "Logout") mark("logout")
  }
  const report = new PerformanceObserver(resources)
  report.observe({ type: "resource", buffered: true })
  const dom = new MutationObserver(check)
  dom.observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true })
  document.addEventListener("submit", submit, true)
  document.addEventListener("click", click, true)
  window.addEventListener("pagehide", resources)
  window.posTimingRunAfterLogin = () => {
    if (location.pathname !== "/login") throw new Error("Enable the test sequence before login.")
    drive = true
  }
  window.__posTimingStop = () => {
    cancelAnimationFrame(frame); dom.disconnect(); report.disconnect()
    document.removeEventListener("submit", submit, true)
    document.removeEventListener("click", click, true)
    window.removeEventListener("pagehide", resources)
    delete window.posTimingRunAfterLogin
    delete window.__posTimingStop
  }
  console.log("POS timing ready. Sign in, visit Products and Customers, then log out. Wait for each visible marker.")
})()
