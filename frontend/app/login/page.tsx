"use client"

import { useRouter } from "next/navigation"
import { useRef, useState } from "react"
import { useQueryClient } from "@tanstack/react-query"
import { beginSessionTransition, endSessionTransition, retireCache, markLoginAttempt, isSessionTransitionActive, withSessionCookieLock } from "@/components/session-cache"

import { Feedback } from "@/components/ui/feedback"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"

export default function LoginPage() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const submitting = useRef(false)

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submitting.current) return
    submitting.current = true

    setLoading(true)
    setError(null)

    try {
      await withSessionCookieLock(async () => {
        if (isSessionTransitionActive()) {
          setError("Finish the pending session change before signing in.")
          return
        }
        const transition = beginSessionTransition()
        try {
          markLoginAttempt(transition)
          await retireCache(queryClient)
          const response = await fetch(
            `${process.env.NEXT_PUBLIC_API_URL}/login`,
            {
              method: "POST",
              credentials: "include",
              signal: AbortSignal.timeout(30_000),
              headers: {
                "Content-Type": "application/json",
              },
              body: JSON.stringify({
                email,
                password,
              }),
            }
          )

          if (!response.ok) {
            const messages: Record<number, string> = {
              401: "Invalid email or password.",
              403: "Your account is unavailable. Contact your administrator.",
              429: "Too many sign-in attempts. Wait before trying again.",
              503: "Sign-in is temporarily unavailable. Please try again later.",
            }
            setError(messages[response.status] ?? "Unable to sign in due to an unexpected server error. Please try again later.")
            return
          }

          router.push("/dashboard")
        } finally {
          endSessionTransition(transition)
        }
      })
    } catch (failure) {
      setError(!navigator.locks
        ? "Open the POS over HTTPS or localhost in a browser that supports Web Locks."
        : failure instanceof DOMException && ["TimeoutError", "AbortError"].includes(failure.name)
          ? "Sign-in timed out. Check your connection before trying again."
          : failure instanceof TypeError
            ? "Unable to connect. Check your network and try again."
            : "Unable to sign in. Please try again later.")
    } finally {
      submitting.current = false
      setLoading(false)
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-muted px-4 py-10">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>Login</CardTitle>
          <CardDescription>
            Sign in to continue to your POS workspace.
          </CardDescription>
        </CardHeader>

        <CardContent>
          <form onSubmit={handleSubmit}>
            <FieldGroup>
              <Field>
                <FieldLabel htmlFor="email">Email</FieldLabel>
                <Input
                  id="email"
                  required
                  type="email"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                />
              </Field>

              <Field>
                <FieldLabel htmlFor="password">Password</FieldLabel>
                <Input
                  id="password"
                  required
                  type="password"
                  placeholder="Password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
              </Field>

              {error ? (
                <Feedback>{error}</Feedback>
              ) : null}

              <Button type="submit" className="w-full" loading={loading} loadingText="Signing in...">
                Login
              </Button>
            </FieldGroup>
          </form>
        </CardContent>
      </Card>
    </main>
  )
}
