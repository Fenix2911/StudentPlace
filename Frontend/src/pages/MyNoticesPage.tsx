import { Link, useSearchParams } from 'react-router'
import type { Opportunity } from '../api'
import { Pager } from '../components/Pager'
import { Status } from '../components/Status'
import { formatDate, OPPORTUNITY_TYPES } from '../format'
import { usePagedApi } from '../hooks'

export function MyNoticesPage() {
  const [params] = useSearchParams()
  const { items, page, hasNext, error, reload } = usePagedApi<Opportunity>(
    '/opportunities/mine',
    params,
  )
  return (
    <main className="page">
      <div className="title-row">
        <h1>Your notices</h1>
        <Link className="button" to="/notices/new">
          Post a notice
        </Link>
      </div>
      {!items ? (
        <Status error={error} onRetry={reload} />
      ) : items.length === 0 ? (
        <p>You haven’t posted anything yet. Your first notice is visible to students at once.</p>
      ) : (
        <ul className="rows">
          {items.map((opportunity) => (
            <li className="row" key={opportunity.id}>
              <div className="row-main">
                <h2>
                  <Link to={`/notices/${opportunity.id}`}>{opportunity.title}</Link>
                </h2>
                <p>{OPPORTUNITY_TYPES[opportunity.type]}</p>
                <p className="muted">Posted {formatDate(opportunity.created_at)}</p>
              </div>
              <p
                className="status"
                data-status={opportunity.accepts_applications ? 'accepted' : 'closed'}
              >
                {opportunity.accepts_applications
                  ? 'Open'
                  : opportunity.status === 'closed'
                    ? 'Closed'
                    : 'Deadline passed'}
              </p>
            </li>
          ))}
        </ul>
      )}
      <Pager page={page} hasNext={hasNext} />
    </main>
  )
}
