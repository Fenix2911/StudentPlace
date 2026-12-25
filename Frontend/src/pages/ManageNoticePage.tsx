import { Link, useNavigate, useParams, useSearchParams } from 'react-router'
import { api, type Application, type Opportunity, type StudentMatch } from '../api'
import { useAuth } from '../auth'
import { Pager } from '../components/Pager'
import { Status } from '../components/Status'
import { StudentCard } from '../components/StudentCard'
import { APPLICATION_STATUSES, formatDate } from '../format'
import { useAction, useApi, usePagedApi } from '../hooks'

type Decision = 'reviewing' | 'accepted' | 'rejected'

const DECISIONS: Record<Decision, string> = {
  reviewing: 'Mark as in review',
  accepted: 'Accept',
  rejected: 'Decline',
}

function ApplicantCard({ application, onChange }: {
  application: Application
  onChange: () => void
}) {
  const { run, busy, error } = useAction(async (status: Decision) => {
    await api(`/applications/${application.id}`, { method: 'PATCH', body: { status } })
    onChange()
  })
  return (
    <StudentCard
      student={application.student}
      email={application.student.email}
      highlight={application.opportunity.skills}
    >
      {application.cover_letter && (
        <blockquote className="prose">{application.cover_letter}</blockquote>
      )}
      <p className="muted">Applied {formatDate(application.created_at)}</p>
      <div className="actions">
        <span className="status" data-status={application.status}>
          {application.status === 'submitted' ? 'New' : APPLICATION_STATUSES[application.status]}
        </span>
        {application.status !== 'withdrawn' &&
          (Object.keys(DECISIONS) as Decision[])
            .filter((decision) => decision !== application.status)
            .map((decision) => (
              <button
                key={decision}
                type="button"
                className={decision === 'accepted' ? undefined : 'secondary'}
                disabled={busy}
                onClick={() => void run(decision)}
              >
                {DECISIONS[decision]}
              </button>
            ))}
        <Link to={`/messages/${application.id}`}>Messages</Link>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </StudentCard>
  )
}

function Applicants({ opportunity }: { opportunity: Opportunity }) {
  const [params] = useSearchParams()
  const { items, page, hasNext, error, reload } = usePagedApi<Application>(
    `/opportunities/${opportunity.id}/applications`,
    params,
  )
  return (
    <section className="stack" aria-labelledby="applicants">
      <h2 id="applicants">Applicants</h2>
      {!items ? (
        <Status error={error} onRetry={reload} />
      ) : items.length === 0 ? (
        <p>Nobody has applied yet.</p>
      ) : (
        <ul className="people">
          {items.map((application) => (
            <ApplicantCard key={application.id} application={application} onChange={reload} />
          ))}
        </ul>
      )}
      <Pager page={page} hasNext={hasNext} />
    </section>
  )
}

function Matches({ opportunity }: { opportunity: Opportunity }) {
  const { data, error, reload } = useApi<StudentMatch[]>(
    `/opportunities/${opportunity.id}/matches?limit=12`,
  )
  return (
    <section className="stack" aria-labelledby="matches">
      <h2 id="matches">Students with matching skills</h2>
      {!data ? (
        <Status error={error} onRetry={reload} />
      ) : data.length === 0 ? (
        <p>
          {opportunity.skills.length === 0
            ? 'Add the skills you need to this notice to see students who have them.'
            : 'No student who can be found by startups has these skills yet.'}
        </p>
      ) : (
        <ul className="people">
          {data.map(({ student, matched_skills }) => (
            <StudentCard key={student.id} student={student} highlight={matched_skills} />
          ))}
        </ul>
      )}
    </section>
  )
}

function NoticeActions({ opportunity, onChange }: {
  opportunity: Opportunity
  onChange: () => void
}) {
  const navigate = useNavigate()
  const path = `/opportunities/${opportunity.id}`
  const isOpen = opportunity.status === 'open'
  const toggle = useAction(async () => {
    await api(path, { method: 'PATCH', body: { status: isOpen ? 'closed' : 'open' } })
    onChange()
  })
  const remove = useAction(async () => {
    if (!window.confirm('Delete this notice and every application to it?')) return
    await api(path, { method: 'DELETE' })
    navigate('/notices')
  })
  const error = toggle.error ?? remove.error
  return (
    <>
      <div className="actions">
        <Link className="button" to="edit">
          Edit
        </Link>
        <button
          type="button"
          className="secondary"
          disabled={toggle.busy}
          onClick={() => void toggle.run()}
        >
          {isOpen ? 'Close to applications' : 'Reopen'}
        </button>
        <button
          type="button"
          className="danger"
          disabled={remove.busy}
          onClick={() => void remove.run()}
        >
          Delete
        </button>
        <Link to={path}>View as a student</Link>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </>
  )
}

export function ManageNoticePage() {
  const { id } = useParams()
  const { account } = useAuth()
  const { data: opportunity, error, reload } = useApi<Opportunity>(`/opportunities/${id}`)

  if (!opportunity) {
    return (
      <main className="page">
        <Status error={error} onRetry={reload} />
      </main>
    )
  }
  if (opportunity.startup.id !== account?.id) {
    return (
      <main className="page">
        <p>This notice belongs to another startup.</p>
      </main>
    )
  }
  return (
    <main className="page">
      <h1>{opportunity.title}</h1>
      {!opportunity.accepts_applications && (
        <p>
          {opportunity.status === 'closed'
            ? 'Closed. Students can’t see it on the noticeboard or apply.'
            : 'The deadline has passed. Edit it to accept applications again.'}
        </p>
      )}
      <NoticeActions opportunity={opportunity} onChange={reload} />
      <Applicants opportunity={opportunity} />
      <Matches opportunity={opportunity} />
    </main>
  )
}
