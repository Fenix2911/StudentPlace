import { Link } from 'react-router'
import { useAuth } from '../auth'

export function HomePage() {
  const { account } = useAuth()
  return (
    <main className="page">
      <h1 className="headline">The noticeboard between your university and startups</h1>
      {account ? (
        <p>
          <Link to="/profile">Complete your profile</Link>
        </p>
      ) : (
        <p className="actions">
          <Link className="button" to="/register">
            Join as a student
          </Link>
          <Link className="button secondary" to="/register?as=startup">
            Join as a startup
          </Link>
        </p>
      )}
    </main>
  )
}
