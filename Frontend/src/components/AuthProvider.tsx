import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, ApiError, SESSION_EXPIRED, token, type Account } from '../api'
import { AuthContext } from '../auth'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [account, setAccount] = useState<Account | null>(null)
  const [restoring, setRestoring] = useState(() => token.get() !== null)
  const [error, setError] = useState<string | null>(null)

  const signOut = useCallback(() => {
    token.clear()
    setAccount(null)
  }, [])

  const signIn = useCallback(async (email: string, password: string) => {
    const { access_token } = await api<{ access_token: string }>('/auth/login', {
      method: 'POST',
      body: { email, password },
    })
    token.set(access_token)
    setAccount(await api<Account>('/auth/me'))
  }, [])

  useEffect(() => {
    window.addEventListener(SESSION_EXPIRED, signOut)
    return () => window.removeEventListener(SESSION_EXPIRED, signOut)
  }, [signOut])

  // Pick up the session from the last visit
  useEffect(() => {
    if (token.get() === null) return
    const controller = new AbortController()
    api<Account>('/auth/me', { signal: controller.signal }).then(
      (restored) => {
        setAccount(restored)
        setRestoring(false)
      },
      (caught: Error) => {
        if (controller.signal.aborted) return
        // An expired session just means signing in again
        if (!(caught instanceof ApiError && caught.status === 401)) setError(caught.message)
        setRestoring(false)
      },
    )
    return () => controller.abort()
  }, [])

  const auth = useMemo(
    () => ({ account, signIn, signOut, setAccount }),
    [account, signIn, signOut],
  )

  if (restoring) return null
  if (error) {
    return (
      <main className="page narrow">
        <p className="error" role="alert">
          {error}
        </p>
        <button type="button" onClick={() => window.location.reload()}>
          Try again
        </button>
      </main>
    )
  }
  return <AuthContext value={auth}>{children}</AuthContext>
}
