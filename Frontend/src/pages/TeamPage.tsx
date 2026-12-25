import type { ReactNode } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { api, type Team, type TeamMember } from '../api'
import { useAuth } from '../auth'
import { SkillTabs } from '../components/SkillTabs'
import { Status } from '../components/Status'
import { StudentCard } from '../components/StudentCard'
import { useAction, useApi } from '../hooks'

interface Request {
  path: string
  method: string
  body?: unknown
  confirm?: string
  /** Where to go afterwards; stays here and refreshes if left out */
  next?: string
}

export function TeamPage() {
  const { id } = useParams()
  const { account } = useAuth()
  const navigate = useNavigate()
  const { data: team, error, reload } = useApi<Team>(`/teams/${id}`)
  const action = useAction(async ({ path, method, body, confirm, next }: Request) => {
    if (confirm && !window.confirm(confirm)) return
    await api(`/teams/${id}${path}`, { method, body })
    if (next) navigate(next)
    else reload()
  })

  if (!team || account?.role !== 'student') {
    return (
      <main className="page">
        <Status error={error} onRetry={reload} />
      </main>
    )
  }

  const isOwner = team.owner_id === account.id
  const own = team.members.find(({ student }) => student.id === account.id)
  const members = team.members.filter(({ status }) => status === 'member')
  const requests = team.members.filter(({ status }) => status === 'requested')
  const button = (label: string, request: Request, className?: string) => (
    <button
      type="button"
      className={className}
      disabled={action.busy}
      onClick={() => void action.run(request)}
    >
      {label}
    </button>
  )
  const card = ({ student, email }: TeamMember, actions?: ReactNode) => (
    <StudentCard
      key={student.id}
      student={student}
      email={email}
      highlight={team.wanted_skills}
    >
      {student.id === team.owner_id && <p className="muted">Team owner</p>}
      {actions && <div className="actions">{actions}</div>}
    </StudentCard>
  )

  return (
    <main className="page">
      <h1>{team.name}</h1>
      <p className="prose">{team.description}</p>
      {team.wanted_skills.length > 0 && (
        <section className="stack" aria-labelledby="skills">
          <h2 id="skills">Skills they need</h2>
          <SkillTabs skills={team.wanted_skills} owned={account.skills} />
        </section>
      )}

      {action.error && (
        <p className="error" role="alert">
          {action.error}
        </p>
      )}
      <div className="actions">
        {isOwner && (
          <>
            <Link className="button" to="edit">
              Edit
            </Link>
            {button(
              'Delete team',
              {
                path: '',
                method: 'DELETE',
                confirm: 'Delete this team for everyone in it?',
                next: '/teams',
              },
              'danger',
            )}
          </>
        )}
        {!own &&
          (team.is_recruiting ? (
            button('Ask to join', { path: '/join', method: 'POST' })
          ) : (
            <p>This team is not looking for new members.</p>
          ))}
        {own?.status === 'requested' && (
          <>
            <p role="status">You asked to join. The owner decides.</p>
            {button(
              'Cancel request',
              { path: `/members/${account.id}`, method: 'DELETE' },
              'secondary',
            )}
          </>
        )}
        {own?.status === 'member' &&
          !isOwner &&
          button(
            'Leave team',
            { path: `/members/${account.id}`, method: 'DELETE', confirm: 'Leave this team?' },
            'secondary',
          )}
      </div>

      {isOwner && requests.length > 0 && (
        <section className="stack" aria-labelledby="requests">
          <h2 id="requests">Want to join</h2>
          <ul className="people">
            {requests.map((request) =>
              card(
                request,
                <>
                  {button('Accept', { path: `/members/${request.student.id}`, method: 'PUT' })}
                  {button(
                    'Decline',
                    { path: `/members/${request.student.id}`, method: 'DELETE' },
                    'secondary',
                  )}
                </>,
              ),
            )}
          </ul>
        </section>
      )}

      <section className="stack" aria-labelledby="members">
        <h2 id="members">Members</h2>
        <ul className="people">
          {members.map((member) =>
            card(
              member,
              isOwner && member.student.id !== account.id && (
                <>
                  {button(
                    'Make owner',
                    {
                      path: '',
                      method: 'PATCH',
                      body: { owner_id: member.student.id },
                      confirm: `Hand this team over to ${member.student.first_name}?`,
                    },
                    'secondary',
                  )}
                  {button(
                    'Remove',
                    {
                      path: `/members/${member.student.id}`,
                      method: 'DELETE',
                      confirm: `Remove ${member.student.first_name} from the team?`,
                    },
                    'secondary',
                  )}
                </>
              ),
            ),
          )}
        </ul>
      </section>
    </main>
  )
}
