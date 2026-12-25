import { Link, NavLink, Outlet } from 'react-router'
import { useAuth } from '../auth'
import { MessagesLink } from './MessagesLink'

export function Layout() {
  const { account, signOut } = useAuth()
  return (
    <>
      <a className="skip-link" href="#content">
        Skip to content
      </a>
      <header className="site-header">
        <Link to="/" className="wordmark">
          StudentPlace
        </Link>
        <nav aria-label="Main">
          <NavLink to="/">Opportunities</NavLink>
          <NavLink to="/events">Events</NavLink>
          {account?.role === 'student' && <NavLink to="/teams">Teams</NavLink>}
          {account?.role === 'student' && <NavLink to="/applications">Applications</NavLink>}
          {account?.role === 'startup' && <NavLink to="/notices">Your notices</NavLink>}
          {account ? (
            <>
              <MessagesLink key={account.id} />
              <NavLink to="/profile">Profile</NavLink>
              <button type="button" className="link" onClick={signOut}>
                Sign out
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login">Sign in</NavLink>
              <NavLink to="/register">Create account</NavLink>
            </>
          )}
        </nav>
      </header>
      <div id="content" tabIndex={-1}>
        <Outlet />
      </div>
    </>
  )
}
