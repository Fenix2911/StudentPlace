import type { FormEvent } from 'react'
import { Link, useLocation, useParams } from 'react-router'
import { api, type Application, type Opportunity } from '../api'
import { useAuth } from '../auth'
import { TextAreaField } from '../components/Field'
import { SkillTabs } from '../components/SkillTabs'
import { StartupName } from '../components/StartupName'
import { Status } from '../components/Status'
import { APPLICATION_STATUSES, formatPlainDate, formatPlace, OPPORTUNITY_TYPES } from '../format'
import { useAction, useApi } from '../hooks'

function ApplyForm({ opportunity, onApplied }: {
  opportunity: Opportunity
  onApplied: () => void
}) {
  const { run, busy, error } = useAction(async (coverLetter: string) => {
    await api(`/opportunities/${opportunity.id}/applications`, {
      method: 'POST',
      body: { cover_letter: coverLetter || null },
    })
    onApplied()
  })

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    void run(String(form.get('cover_letter')).trim())
  }

  return (
    <form onSubmit={onSubmit}>
      <TextAreaField
        label="Message to the startup (optional)"
        name="cover_letter"
        maxLength={5000}
        hint={`${opportunity.startup.name} will see your profile and email address.`}
      />
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button disabled={busy}>Apply</button>
    </form>
  )
}

function StudentActions({ opportunity }: { opportunity: Opportunity }) {
  const { data, error, reload } = useApi<Application[]>(
    `/applications/mine?opportunity_id=${opportunity.id}`,
  )
  if (!data) return <Status error={error} onRetry={reload} />
  const application = data[0]

  if (application && application.status !== 'withdrawn') {
    return (
      <p role="status">
        You applied to this. Status: {APPLICATION_STATUSES[application.status].toLowerCase()}.{' '}
        <Link to="/applications">See your applications</Link>
      </p>
    )
  }
  if (!opportunity.accepts_applications) return null
  return <ApplyForm opportunity={opportunity} onApplied={reload} />
}

export function OpportunityPage() {
  const { id } = useParams()
  const { account } = useAuth()
  const location = useLocation()
  const { data: opportunity, error, reload } = useApi<Opportunity>(`/opportunities/${id}`)

  if (!opportunity) {
    return (
      <main className="page narrow">
        <Status error={error} onRetry={reload} />
      </main>
    )
  }

  const place = formatPlace(opportunity)
  return (
    <main className="page narrow">
      <article className="notice large" data-type={opportunity.type}>
        <div className="notice-sheet">
          <p>{OPPORTUNITY_TYPES[opportunity.type]}</p>
          <h1>{opportunity.title}</h1>
          <p>
            <Link to={`/startups/${opportunity.startup.id}`}>
              <StartupName startup={opportunity.startup} />
            </Link>
          </p>
          <dl className="facts">
            {place && (
              <div>
                <dt>Where</dt>
                <dd>{place}</dd>
              </div>
            )}
            {opportunity.compensation && (
              <div>
                <dt>Pay</dt>
                <dd>{opportunity.compensation}</dd>
              </div>
            )}
            {opportunity.deadline && (
              <div>
                <dt>Apply by</dt>
                <dd>{formatPlainDate(opportunity.deadline)}</dd>
              </div>
            )}
          </dl>
          <p className="prose">{opportunity.description}</p>
        </div>
        <SkillTabs
          skills={opportunity.skills}
          owned={account?.role === 'student' ? account.skills : undefined}
        />
      </article>
      {!opportunity.accepts_applications && <p>This is no longer open for applications.</p>}
      {account?.role === 'student' && <StudentActions opportunity={opportunity} />}
      {account?.id === opportunity.startup.id && (
        <p>
          <Link to={`/notices/${opportunity.id}`}>Manage this notice</Link>
        </p>
      )}
      {!account && opportunity.accepts_applications && (
        <p className="actions">
          <Link className="button" to="/login" state={{ from: location.pathname }}>
            Sign in to apply
          </Link>
          <Link to="/register">Create a student account</Link>
        </p>
      )}
    </main>
  )
}
