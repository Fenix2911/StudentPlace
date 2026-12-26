import { Link } from 'react-router'

export function NotFoundPage() {
  return (
    <main className="page narrow">
      <h1>This page doesn’t exist</h1>
      <p>
        The link may be old or mistyped. <Link to="/">Go to the home page</Link>
      </p>
    </main>
  )
}
