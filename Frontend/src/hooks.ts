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

const PAGE_SIZE = 24

/** Load one page of a list, following the `page` number in the address bar. */
export function usePagedApi<T>(path: string, params: URLSearchParams) {
  const page = Math.max(1, Math.floor(Number(params.get('page'))) || 1)
  const query = new URLSearchParams(params)
  query.delete('page')
  query.set('skip', String((page - 1) * PAGE_SIZE))
  // One extra row tells us whether there is a next page
  query.set('limit', String(PAGE_SIZE + 1))
  const { data, error, reload } = useApi<T[]>(`${path}?${query}`)
  return {
    items: data?.slice(0, PAGE_SIZE),
    page,
    hasNext: (data?.length ?? 0) > PAGE_SIZE,
    error,
    reload,
  }
}

/** Call `action` every `seconds` while the browser tab is visible. */
export function usePolling(action: () => void, seconds: number, enabled = true) {
  useEffect(() => {
    if (!enabled) return
    const poll = () => {
      if (!document.hidden) action()
    }
    const timer = setInterval(poll, seconds * 1000)
    // Catch up at once when the reader comes back
    document.addEventListener('visibilitychange', poll)
    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', poll)
    }
  }, [action, seconds, enabled])
}
