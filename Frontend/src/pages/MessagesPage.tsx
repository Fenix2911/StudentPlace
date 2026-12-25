import { Link, useSearchParams } from 'react-router'
import type { Conversation } from '../api'
import { useAuth } from '../auth'
import { Pager } from '../components/Pager'
import { Status } from '../components/Status'
import { formatTime } from '../format'
import { usePagedApi, usePolling } from '../hooks'

export function MessagesPage() {
  const { account } = useAuth()
  const [params] = useSearchParams()
  const { items, page, hasNext, error, reload } = usePagedApi<Conversation>(
    '/conversations',
    params,
  )
  usePolling(reload, 15)
  const isStudent = account?.role === 'student'

  return (
    <main className="page">
      <h1>Messages</h1>
      {!items ? (
        <Status error={error} onRetry={reload} />
      ) : items.length === 0 ? (
        <p>
          No messages yet. You can start a chat from{' '}
          {isStudent ? (
            <Link to="/applications">one of your applications</Link>
          ) : (
            <>
              an applicant under <Link to="/notices">your notices</Link>
            </>
          )}
          .
        </p>
      ) : (
        <ul className="rows">
          {items.map(({ application, last_message, unread_count }) => (
            <li className="row" key={application.id}>
              <div className="row-main">
                <h2>
                  <Link to={`/messages/${application.id}`}>
                    {isStudent
                      ? application.opportunity.startup.name
                      : `${application.student.first_name} ${application.student.last_name}`}
                  </Link>
                </h2>
                <p className="muted">{application.opportunity.title}</p>
                <p className="one-line">
                  {last_message.sender === account?.role && 'You: '}
                  {last_message.body}
                </p>
              </div>
              {unread_count > 0 && <p className="status">{unread_count} unread</p>}
              <p className="muted">{formatTime(last_message.created_at)}</p>
            </li>
          ))}
        </ul>
      )}
      <Pager page={page} hasNext={hasNext} />
    </main>
  )
}
