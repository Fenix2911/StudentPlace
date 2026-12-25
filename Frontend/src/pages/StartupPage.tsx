import { useParams, useSearchParams } from 'react-router'
import type { Opportunity, StartupPublic } from '../api'
import { Notice } from '../components/Notice'
import { Pager } from '../components/Pager'
import { StartupName } from '../components/StartupName'
import { Status } from '../components/Status'
import { useApi, usePagedApi } from '../hooks'

function StartupNotices({ startupId }: { startupId: string }) {
  const [params] = useSearchParams()
  const query = new URLSearchParams({ startup_id: startupId, page: params.get('page') ?? '1' })
  const { items, page, hasNext, error, reload } = usePagedApi<Opportunity>(
    '/opportunities/',
    query,
  )
  return (
    <section className="stack" aria-labelledby="notices">
      <h2 id="notices">Open notices</h2>
      {!items ? (
        <Status error={error} onRetry={reload} />
      ) : items.length === 0 ? (
        <p>Nothing open right now.</p>
      ) : (
        <div className="board">
          {items.map((opportunity) => (
            <Notice key={opportunity.id} opportunity={opportunity} />
          ))}
        </div>
      )}
      <Pager page={page} hasNext={hasNext} />
    </section>
  )
}

export function StartupPage() {
  const { id = '' } = useParams()
  const { data: startup, error, reload } = useApi<StartupPublic>(`/startups/${id}`)

  if (!startup) {
    return (
      <main className="page">
        <Status error={error} onRetry={reload} />
      </main>
    )
  }
  return (
    <main className="page">
      <h1>
        <StartupName startup={startup} />
      </h1>
      {startup.tagline && <p className="lead">{startup.tagline}</p>}
      <dl className="facts">
        {startup.industry && (
          <div>
            <dt>Industry</dt>
            <dd>{startup.industry}</dd>
          </div>
        )}
        {startup.location && (
          <div>
            <dt>Location</dt>
            <dd>{startup.location}</dd>
          </div>
        )}
        {startup.website && (
          <div>
            <dt>Website</dt>
            <dd>
              <a href={startup.website} target="_blank" rel="noreferrer">
                {new URL(startup.website).hostname}
              </a>
            </dd>
          </div>
        )}
      </dl>
      {startup.description && <p className="prose">{startup.description}</p>}
      <StartupNotices startupId={startup.id} />
    </main>
  )
}
