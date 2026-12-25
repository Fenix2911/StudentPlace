import type { FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router'
import { api, type EventItem } from '../api'
import { useAuth } from '../auth'
import { Field, TextAreaField } from '../components/Field'
import { Status } from '../components/Status'
import { toLocalInput } from '../format'
import { readForm } from '../forms'
import { useAction, useApi } from '../hooks'

function EventForm({ event }: { event?: EventItem }) {
  const navigate = useNavigate()
  const { run, busy, error } = useAction(async (fields: Record<string, unknown>) => {
    const saved = await api<EventItem>(event ? `/events/${event.id}` : '/events/', {
      method: event ? 'PATCH' : 'POST',
      body: fields,
    })
    navigate(`/events/${saved.id}`)
  })

  function onSubmit(submitted: FormEvent<HTMLFormElement>) {
    submitted.preventDefault()
    const fields = readForm(submitted.currentTarget)
    void run({
      ...fields,
      // The inputs hold local time; the API expects a time zone
      start_time: new Date(String(fields.start_time)).toISOString(),
      end_time: new Date(String(fields.end_time)).toISOString(),
    })
  }

  return (
    <form onSubmit={onSubmit}>
      <Field
        label="Name"
        name="name"
        minLength={3}
        maxLength={255}
        defaultValue={event?.name}
        required
      />
      <TextAreaField
        label="Description"
        name="description"
        minLength={3}
        maxLength={5000}
        defaultValue={event?.description}
        required
      />
      <div className="columns">
        <Field
          label="Starts"
          name="start_time"
          type="datetime-local"
          defaultValue={event && toLocalInput(event.start_time)}
          required
        />
        <Field
          label="Ends"
          name="end_time"
          type="datetime-local"
          defaultValue={event && toLocalInput(event.end_time)}
          required
        />
      </div>
      <div className="columns">
        <Field
          label="Location"
          name="location"
          maxLength={255}
          hint="An address, or a link for online events"
          defaultValue={event?.location ?? ''}
        />
        <Field
          label="Places"
          name="capacity"
          type="number"
          min={1}
          max={100000}
          hint="Leave empty for no limit"
          defaultValue={event?.capacity ?? ''}
        />
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button disabled={busy}>{event ? 'Save changes' : 'Publish event'}</button>
    </form>
  )
}

export function NewEventPage() {
  return (
    <main className="page narrow">
      <h1>Host an event</h1>
      <EventForm />
    </main>
  )
}

export function EditEventPage() {
  const { id } = useParams()
  const { account } = useAuth()
  const { data, error, reload } = useApi<EventItem>(`/events/${id}`)
  return (
    <main className="page narrow">
      <h1>Edit event</h1>
      {!data ? (
        <Status error={error} onRetry={reload} />
      ) : data.startup.id === account?.id ? (
        <EventForm event={data} />
      ) : (
        <p>This event belongs to another startup.</p>
      )}
    </main>
  )
}
