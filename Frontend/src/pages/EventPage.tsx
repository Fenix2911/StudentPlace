import { Link, useLocation, useNavigate, useParams, useSearchParams } from 'react-router'
import { api, type EventItem, type StudentPublic } from '../api'
import { useAuth } from '../auth'
import { Pager } from '../components/Pager'
import { StartupName } from '../components/StartupName'
import { Status } from '../components/Status'
import { StudentCard } from '../components/StudentCard'
import { formatDateTimeRange } from '../format'
import { useAction, useApi, usePagedApi } from '../hooks'

function hasEnded(event: EventItem): boolean {
  return new Date(event.end_time).getTime() < Date.now()
}

function StudentActions({ event, onChange }: { event: EventItem; onChange: () => void }) {
  const attending = useApi<EventItem[]>(`/events/attending?event_id=${event.id}`)
  const isGoing = (attending.data?.length ?? 0) > 0
  const { run, busy, error } = useAction(async () => {
    await api(`/events/${event.id}/attendance`, { method: isGoing ? 'DELETE' : 'PUT' })
    attending.reload()
    onChange()
  })

  if (!attending.data) return <Status error={attending.error} onRetry={attending.reload} />
  if (hasEnded(event)) return <p>This event has ended.</p>
  const isFull = event.capacity !== null && event.attendee_count >= event.capacity
  if (isFull && !isGoing) return <p>Every place is taken.</p>
  return (
    <>
      {isGoing && <p role="status">You’re going.</p>}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button
        type="button"
        className={isGoing ? 'secondary' : undefined}
        disabled={busy}
        onClick={() => void run()}
      >
        {isGoing ? 'Cancel my place' : 'Sign up'}
      </button>
    </>
  )
}

function HostTools({ event }: { event: EventItem }) {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const attendees = usePagedApi<StudentPublic>(`/events/${event.id}/attendees`, params)
  const { run, busy, error } = useAction(async () => {
    if (!window.confirm('Delete this event? Everyone’s place will be cancelled.')) return
    await api(`/events/${event.id}`, { method: 'DELETE' })
    navigate('/events')
  })
  return (
    <>
      <div className="actions">
        <Link className="button" to="edit">
          Edit
        </Link>
        <button type="button" className="danger" disabled={busy} onClick={() => void run()}>
          Delete
        </button>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <section className="stack" aria-labelledby="attendees">
        <h2 id="attendees">Signed up</h2>
        {!attendees.items ? (
          <Status error={attendees.error} onRetry={attendees.reload} />
        ) : attendees.items.length === 0 ? (
          <p>Nobody has signed up yet.</p>
        ) : (
          <ul className="people">
            {attendees.items.map((student) => (
              <StudentCard key={student.id} student={student} />
            ))}
          </ul>
        )}
        <Pager page={attendees.page} hasNext={attendees.hasNext} />
      </section>
    </>
  )
}

export function EventPage() {
  const { id } = useParams()
  const { account } = useAuth()
  const location = useLocation()
  const { data: event, error, reload } = useApi<EventItem>(`/events/${id}`)

  if (!event) {
    return (
      <main className="page narrow">
        <Status error={error} onRetry={reload} />
      </main>
    )
  }
  return (
    <main className="page narrow">
      <h1>{event.name}</h1>
      <dl className="facts">
        <div>
          <dt>When</dt>
          <dd>{formatDateTimeRange(event.start_time, event.end_time)}</dd>
        </div>
        {event.location && (
          <div>
            <dt>Where</dt>
            <dd>{event.location}</dd>
          </div>
        )}
        <div>
          <dt>Host</dt>
          <dd>
            <Link to={`/startups/${event.startup.id}`}>
              <StartupName startup={event.startup} />
            </Link>
          </dd>
        </div>
        <div>
          <dt>Going</dt>
          <dd>
            {event.capacity === null
              ? event.attendee_count
              : `${event.attendee_count} of ${event.capacity}`}
          </dd>
        </div>
      </dl>
      <p className="prose">{event.description}</p>
      {account?.role === 'student' && <StudentActions event={event} onChange={reload} />}
      {account?.id === event.startup.id && <HostTools event={event} />}
      {!account && !hasEnded(event) && (
        <p>
          <Link className="button" to="/login" state={{ from: location.pathname }}>
            Sign in to join
          </Link>
        </p>
      )}
    </main>
  )
}
