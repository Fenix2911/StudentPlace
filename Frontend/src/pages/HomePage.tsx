import type { FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import type { Opportunity, OpportunityMatch } from '../api'
import { useAuth } from '../auth'
import { Notice } from '../components/Notice'
import { Pager } from '../components/Pager'
import { Status } from '../components/Status'
import { OPPORTUNITY_TYPES } from '../format'
import { useApi, usePagedApi } from '../hooks'

function Recommendations({ hasSkills }: { hasSkills: boolean }) {
  const { data } = useApi<OpportunityMatch[]>(
    hasSkills ? '/students/me/recommendations?limit=3' : null,
  )
  if (!hasSkills) {
    return (
      <p>
        <Link to="/profile">Add your skills</Link> to see which notices match you.
      </p>
    )
  }
  if (!data?.length) return null
  return (
    <section className="stack" aria-labelledby="matches">
      <h2 id="matches">Matches your skills</h2>
      <div className="board">
        {data.map(({ opportunity }) => (
          <Notice key={opportunity.id} opportunity={opportunity} />
        ))}
      </div>
    </section>
  )
}

function Filters({ params, onChange }: {
  params: URLSearchParams
  onChange: (params: URLSearchParams) => void
}) {
  function apply(form: HTMLFormElement) {
    const next = new URLSearchParams()
    for (const [name, value] of new FormData(form)) {
      const text = String(value).trim()
      if (text) next.set(name, text)
    }
    onChange(next)
  }

  return (
    <form
      className="filters"
      role="search"
      // Start over when the address changes, for example with the back button
      key={params.toString()}
      onSubmit={(event: FormEvent<HTMLFormElement>) => {
        event.preventDefault()
        apply(event.currentTarget)
      }}
    >
      <div className="field">
        <label htmlFor="q">Search</label>
        <input id="q" name="q" type="search" maxLength={100} defaultValue={params.get('q') ?? ''} />
      </div>
      <div className="field">
        <label htmlFor="skill">Skill</label>
        <input id="skill" name="skill" maxLength={50} defaultValue={params.get('skill') ?? ''} />
      </div>
      <div className="field">
        <label htmlFor="type">Type</label>
        <select id="type" name="type" defaultValue={params.get('type') ?? ''}>
          <option value="">Any</option>
          {Object.entries(OPPORTUNITY_TYPES).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      <label className="checkbox">
        <input
          type="checkbox"
          name="remote"
          value="true"
          defaultChecked={params.get('remote') === 'true'}
        />
        Remote possible
      </label>
      <button>Search</button>
    </form>
  )
}

export function HomePage() {
  const { account } = useAuth()
  const [params, setParams] = useSearchParams()
  const { items, page, hasNext, error, reload } = usePagedApi<Opportunity>(
    '/opportunities/',
    params,
  )
  const isFiltered = params.size > 0

  return (
    <main className="page">
      {!account && (
        <>
          <h1 className="headline">The noticeboard between your university and startups</h1>
          <p className="actions">
            <Link className="button" to="/register">
              Join as a student
            </Link>
            <Link className="button secondary" to="/register?as=startup">
              Join as a startup
            </Link>
          </p>
        </>
      )}
      {account && <h1>Opportunities</h1>}
      {account?.role === 'student' && !isFiltered && (
        <Recommendations hasSkills={account.skills.length > 0} />
      )}
      <section className="stack" aria-labelledby="all">
        <h2 id="all">{isFiltered ? 'Search results' : 'Latest notices'}</h2>
        <Filters params={params} onChange={setParams} />
        {!items ? (
          <Status error={error} onRetry={reload} />
        ) : items.length === 0 ? (
          <p>
            {isFiltered ? (
              <>
                Nothing matches this search. <Link to="/">Show every notice</Link>
              </>
            ) : (
              'No startup has posted anything yet. Check back soon.'
            )}
          </p>
        ) : (
          <div className="board">
            {items.map((opportunity) => (
              <Notice key={opportunity.id} opportunity={opportunity} />
            ))}
          </div>
        )}
        <Pager page={page} hasNext={hasNext} />
      </section>
    </main>
  )
}
