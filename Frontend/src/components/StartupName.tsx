import type { StartupSummary } from '../api'

export function StartupName({ startup }: { startup: StartupSummary }) {
  return (
    <span className="startup-name">
      {startup.name}
      {startup.is_verified && (
        <svg viewBox="0 0 16 16" role="img" aria-label="Verified startup">
          <title>Verified startup</title>
          <circle cx="8" cy="8" r="8" fill="currentColor" />
          <path d="M4.5 8.2 7 10.7l4.6-5" fill="none" stroke="#fff" strokeWidth="1.8" />
        </svg>
      )}
    </span>
  )
}
