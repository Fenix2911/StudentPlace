import { Link, useSearchParams } from 'react-router'
import type { EventItem } from '../api'
import { useAuth } from '../auth'
import { EventRow } from '../components/EventRow'
import { Pager } from '../components/Pager'
import { Status } from '../components/Status'
import { useApi, usePagedApi } from '../hooks'

function Places({ event }: { event: EventItem }) {
  if (event.capacity === null) return <p>{event.attendee_count} going</p>
  const left = event.capacity - event.attendee_count
  return <p>{left > 0 ? `${left} of ${event.capacity} places left` : 'Full'}</p>
}

/** The reader's own events: hosted ones for startups, signed-up ones for students. */
function OwnEvents({ role }: { role: 'student' | 'startup' }) {
  const path = role === 'startup' ? '/events/mine' : '/events/attending'
  const { data, error, reload } = useApi<EventItem[]>(`${path}?limit=100`)
  if (!data && !error) return null
  return (
    <section className="stack" aria-labelledby="own">
      <h2 id="own">{role === 'startup' ? 'Hosted by you' : 'You signed up for'}</h2>
      {!data ? (
        <Status error={error} onRetry={reload} />
      ) : data.length === 0 ? (
        <p>
          {role === 'startup'
            ? 'You haven’t hosted an event yet.'
            : 'Nothing yet. Pick an event below.'}
        </p>
      ) : (
        <ul className="rows">
          {data.map((event) => (
            <EventRow key={event.id} event={event}>
              <Places event={event} />
            </EventRow>
          ))}
        </ul>
      )}
    </section>
  )
}

export function EventsPage() {
  const { account } = useAuth()
  const [params] = useSearchParams()
  const { items, page, hasNext, error, reload } = usePagedApi<EventItem>('/events/', params)
  return (
    <main className="page">
      <div className="title-row">
        <h1>Events</h1>
        {account?.role === 'startup' && (
          <Link className="button" to="/events/new">
            Host an event
          </Link>
        )}
      </div>
      {account && <OwnEvents role={account.role} />}
      <section className="stack" aria-labelledby="upcoming">
        <h2 id="upcoming">Coming up</h2>
        {!items ? (
          <Status error={error} onRetry={reload} />
        ) : items.length === 0 ? (
          <p>No events are planned right now.</p>
        ) : (
          <ul className="rows">
            {items.map((event) => (
              <EventRow key={event.id} event={event}>
                <Places event={event} />
              </EventRow>
            ))}
          </ul>
        )}
        <Pager page={page} hasNext={hasNext} />
      </section>
    </main>
  )
}
