import { useEffect } from 'react'
import { NavLink, useLocation } from 'react-router'
import { MESSAGES_READ, type Conversation } from '../api'
import { useApi, usePolling } from '../hooks'

/** Navigation link with the number of unread messages. */
export function MessagesLink() {
  const { pathname } = useLocation()
  const { data, reload } = useApi<Conversation[]>('/conversations?limit=100')
  usePolling(reload, 30)
  useEffect(reload, [pathname, reload])
  useEffect(() => {
    window.addEventListener(MESSAGES_READ, reload)
    return () => window.removeEventListener(MESSAGES_READ, reload)
  }, [reload])

  const unread = data?.reduce((sum, chat) => sum + chat.unread_count, 0) ?? 0
  return (
    <NavLink to="/messages">
      Messages
      {unread > 0 && (
        <span className="badge">
          {unread}
          <span className="visually-hidden"> unread</span>
        </span>
      )}
    </NavLink>
  )
}
