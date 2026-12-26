import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router'
import { api, MESSAGES_READ, type Application, type Message } from '../api'
import { useAuth } from '../auth'
import { TextAreaField } from '../components/Field'
import { Status } from '../components/Status'
import { formatTime } from '../format'
import { useAction, useApi, usePolling } from '../hooks'

const PAGE_SIZE = 50

function Thread({ application }: { application: Application }) {
  const { account } = useAuth()
  const path = `/applications/${application.id}/messages`
  const { data: latest, error, reload } = useApi<Message[]>(`${path}?limit=${PAGE_SIZE}`)
  usePolling(reload, 5)

  // Messages from before the latest page, loaded on request
  const [older, setOlder] = useState<Message[]>([])
  const [reachedStart, setReachedStart] = useState(false)
  // The latest page moves on as messages arrive, so `older` can overlap with it
  const known = new Map([...older, ...(latest ?? [])].map((message) => [message.id, message]))
  const messages = [...known.values()].sort((a, b) => a.created_at.localeCompare(b.created_at))

  const loadOlder = useAction(async () => {
    const before = encodeURIComponent(messages[0].created_at)
    const batch = await api<Message[]>(`${path}?limit=${PAGE_SIZE}&before=${before}`)
    // Keep everything shown so far, so nothing is lost when the latest page moves on
    setOlder([...batch, ...messages])
    setReachedStart(batch.length < PAGE_SIZE)
  })

  const hasUnread = latest?.some(({ sender, read_at }) => sender !== account?.role && !read_at)
  useEffect(() => {
    // If this fails the messages stay unread, and the next visit tries again
    if (!hasUnread) return
    api(`${path}/read`, { method: 'POST' }).then(
      () => {
        reload()
        window.dispatchEvent(new Event(MESSAGES_READ))
      },
      () => {},
    )
  }, [hasUnread, path, reload])

  const end = useRef<HTMLDivElement>(null)
  const lastId = messages.at(-1)?.id
  useEffect(() => {
    end.current?.scrollIntoView({ block: 'nearest' })
  }, [lastId])

  const send = useAction(async (form: HTMLFormElement) => {
    const body = String(new FormData(form).get('body')).trim()
    if (!body) return
    await api(path, { method: 'POST', body: { body } })
    form.reset()
    reload()
  })

  if (!latest) return <Status error={error} onRetry={reload} />
  return (
    <>
      {latest.length === PAGE_SIZE && !reachedStart && (
        <button
          type="button"
          className="secondary"
          disabled={loadOlder.busy}
          onClick={() => void loadOlder.run()}
        >
          Show older messages
        </button>
      )}
      {loadOlder.error && <p className="error">{loadOlder.error}</p>}
      {messages.length === 0 && <p>No messages yet. Say hello.</p>}
      <ol className="chat" aria-live="polite">
        {messages.map((message) => (
          <li key={message.id} className={message.sender === account?.role ? 'mine' : undefined}>
            <p className="prose">{message.body}</p>
            <p className="hint">{formatTime(message.created_at)}</p>
          </li>
        ))}
      </ol>
      <div ref={end} />
      {application.status === 'withdrawn' ? (
        <p>This application was withdrawn, so the chat is closed.</p>
      ) : (
        <form
          onSubmit={(event: FormEvent<HTMLFormElement>) => {
            event.preventDefault()
            void send.run(event.currentTarget)
          }}
        >
          <TextAreaField label="Your message" name="body" rows={3} maxLength={5000} required />
          {send.error && (
            <p className="error" role="alert">
              {send.error}
            </p>
          )}
          <button disabled={send.busy}>Send</button>
        </form>
      )}
    </>
  )
}

export function ChatPage() {
  const { id } = useParams()
  const { account } = useAuth()
  const { data: application, error, reload } = useApi<Application>(`/applications/${id}`)

  if (!application) {
    return (
      <main className="page narrow">
        <Status error={error} onRetry={reload} />
      </main>
    )
  }
  const { opportunity, student } = application
  const isStudent = account?.role === 'student'
  return (
    <main className="page narrow">
      <div>
        <h1>{isStudent ? opportunity.startup.name : `${student.first_name} ${student.last_name}`}</h1>
        <p>
          About{' '}
          <Link to={`/${isStudent ? 'opportunities' : 'notices'}/${opportunity.id}`}>
            {opportunity.title}
          </Link>
        </p>
      </div>
      <Thread key={application.id} application={application} />
    </main>
  )
}
