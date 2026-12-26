import { useSearchParams } from 'react-router'

/** Previous/next buttons that keep the page number in the address bar. */
export function Pager({ page, hasNext }: { page: number; hasNext: boolean }) {
  const [params, setParams] = useSearchParams()
  if (page === 1 && !hasNext) return null

  function go(to: number) {
    const next = new URLSearchParams(params)
    if (to === 1) next.delete('page')
    else next.set('page', String(to))
    setParams(next)
    window.scrollTo(0, 0)
  }

  return (
    <nav className="actions" aria-label="Pages">
      <button type="button" className="secondary" disabled={page === 1} onClick={() => go(page - 1)}>
        Previous
      </button>
      <span>Page {page}</span>
      <button type="button" className="secondary" disabled={!hasNext} onClick={() => go(page + 1)}>
        Next
      </button>
    </nav>
  )
}
