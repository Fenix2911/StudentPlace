interface Props {
  error?: string
  onRetry: () => void
}

/** Shown in place of content that is loading or failed to load. */
export function Status({ error, onRetry }: Props) {
  if (!error) return <p role="status">Loading…</p>
  return (
    <div className="actions" role="alert">
      <p className="error">{error}</p>
      <button type="button" className="secondary" onClick={onRetry}>
        Try again
      </button>
    </div>
  )
}
