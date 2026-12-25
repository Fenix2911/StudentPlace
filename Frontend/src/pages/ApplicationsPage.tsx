import { Link, useSearchParams } from 'react-router'
import { api, type Application } from '../api'
import { Pager } from '../components/Pager'
import { StartupName } from '../components/StartupName'
import { Status } from '../components/Status'
import { APPLICATION_STATUSES, formatDate } from '../format'
import { useAction, usePagedApi } from '../hooks'

function ApplicationRow({ application, onChange }: {
  application: Application
  onChange: () => void
}) {
  const { run, busy, error } = useAction(async () => {
    if (!window.confirm(`Withdraw your application for “${application.opportunity.title}”?`)) return
    await api(`/applications/${application.id}/withdraw`, { method: 'POST' })
    onChange()
  })
  const canWithdraw = !['withdrawn', 'rejected'].includes(application.status)
  return (
    <li className="row">
      <div className="row-main">
        <h2>
          <Link to={`/opportunities/${application.opportunity.id}`}>
            {application.opportunity.title}
          </Link>
        </h2>
        <p>
          <StartupName startup={application.opportunity.startup} />
        </p>
        <p className="muted">Applied {formatDate(application.created_at)}</p>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </div>
      <p className="status" data-status={application.status}>
        {APPLICATION_STATUSES[application.status]}
      </p>
      <div className="actions">
        <Link to={`/messages/${application.id}`}>Messages</Link>
        {canWithdraw && (
          <button type="button" className="secondary" disabled={busy} onClick={() => void run()}>
            Withdraw
          </button>
        )}
      </div>
    </li>
  )
}

export function ApplicationsPage() {
  const [params] = useSearchParams()
  const { items, page, hasNext, error, reload } = usePagedApi<Application>(
    '/applications/mine',
    params,
  )
  return (
    <main className="page">
      <h1>Your applications</h1>
      {!items ? (
        <Status error={error} onRetry={reload} />
      ) : items.length === 0 ? (
        <p>
          You haven’t applied to anything yet. <Link to="/">Look at the noticeboard</Link>
        </p>
      ) : (
        <ul className="rows">
          {items.map((application) => (
            <ApplicationRow key={application.id} application={application} onChange={reload} />
          ))}
        </ul>
      )}
      <Pager page={page} hasNext={hasNext} />
    </main>
  )
}
