import { useCallback, useEffect, useState } from 'react'
import { api } from './api'

interface Result<T> {
  key: string
  data?: T
  error?: string
}

/** Load `path` and keep it in state. Pass null to load nothing. */
export function useApi<T>(path: string | null) {
  const [version, setVersion] = useState(0)
  const [result, setResult] = useState<Result<T> | null>(null)

  useEffect(() => {
    if (path === null) return
    const controller = new AbortController()
    api<T>(path, { signal: controller.signal }).then(
      (data) => setResult({ key: path, data }),
      (error: Error) => {
        if (!controller.signal.aborted) setResult({ key: path, error: error.message })
      },
    )
    return () => controller.abort()
  }, [path, version])

  const reload = useCallback(() => setVersion((current) => current + 1), [])
  // Ignore a result that belongs to a previous path
  const current = result?.key === path ? result : null
  return { data: current?.data, error: current?.error, reload }
}

/** Run an action once at a time, tracking whether it is busy and why it failed. */
export function useAction<Args extends unknown[]>(action: (...args: Args) => Promise<void>) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function run(...args: Args) {
    if (busy) return
    setBusy(true)
    setError(null)
    try {
      await action(...args)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  return { run, busy, error }
}
