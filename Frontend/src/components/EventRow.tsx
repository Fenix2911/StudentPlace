import type { ReactNode } from 'react'
import { Link } from 'react-router'
import type { EventItem } from '../api'
import { formatDateTimeRange, formatDay, formatMonth } from '../format'
import { StartupName } from './StartupName'

export function EventRow({ event, children }: { event: EventItem; children?: ReactNode }) {
  return (
    <li className="row">
      <p className="date-block" aria-hidden="true">
        <strong>{formatDay(event.start_time)}</strong>
        {formatMonth(event.start_time)}
      </p>
      <div className="row-main">
        <h3>
          <Link to={`/events/${event.id}`}>{event.name}</Link>
        </h3>
        <p>
          <StartupName startup={event.startup} />
          {event.location && <>, {event.location}</>}
        </p>
        <p className="muted">{formatDateTimeRange(event.start_time, event.end_time)}</p>
      </div>
      {children}
    </li>
  )
}
