import type { FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import type { Team } from '../api'
import { useAuth } from '../auth'
import { Pager } from '../components/Pager'
import { SkillTabs } from '../components/SkillTabs'
import { Status } from '../components/Status'
import { useApi, usePagedApi } from '../hooks'

function TeamCard({ team }: { team: Team }) {
  const { account } = useAuth()
  const members = team.members.filter(({ status }) => status === 'member').length
  const requests = team.members.length - members
  const own = team.members.find(({ student }) => student.id === account?.id)
  return (
    <li className="person">
      <div className="person-sheet">
        <h3>
          <Link to={`/teams/${team.id}`}>{team.name}</Link>
        </h3>
        <p className="three-lines">{team.description}</p>
        <p className="muted">{members === 1 ? '1 member' : `${members} members`}</p>
        {own?.status === 'requested' && <p>You asked to join</p>}
        {team.owner_id === account?.id && requests > 0 && (
          <p>
            <span className="status">
              {requests === 1 ? '1 person wants to join' : `${requests} people want to join`}
            </span>
          </p>
        )}
      </div>
      <SkillTabs
        skills={team.wanted_skills}
        owned={account?.role === 'student' ? account.skills : undefined}
      />
    </li>
  )
}

function OwnTeams() {
  const { data, error, reload } = useApi<Team[]>('/teams/mine?limit=100')
  if (error) return <Status error={error} onRetry={reload} />
  if (!data?.length) return null
  return (
    <section className="stack" aria-labelledby="own">
      <h2 id="own">Your teams</h2>
      <ul className="people">
        {data.map((team) => (
          <TeamCard key={team.id} team={team} />
        ))}
      </ul>
    </section>
  )
}

export function TeamsPage() {
  const [params, setParams] = useSearchParams()
  const { items, page, hasNext, error, reload } = usePagedApi<Team>('/teams/', params)
  const isFiltered = params.has('q') || params.has('skill')

  function onSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const next = new URLSearchParams()
    for (const [name, value] of new FormData(event.currentTarget)) {
      const text = String(value).trim()
      if (text) next.set(name, text)
    }
    setParams(next)
  }

  return (
    <main className="page">
      <div className="title-row">
        <h1>Teams</h1>
        <Link className="button" to="/teams/new">
          Start a team
        </Link>
      </div>
      <p>Find other students to build something with.</p>
      <OwnTeams />
      <section className="stack" aria-labelledby="recruiting">
        <h2 id="recruiting">Looking for people</h2>
        <form className="filters" role="search" key={params.toString()} onSubmit={onSearch}>
          <div className="field">
            <label htmlFor="q">Search</label>
            <input
              id="q"
              name="q"
              type="search"
              maxLength={100}
              defaultValue={params.get('q') ?? ''}
            />
          </div>
          <div className="field">
            <label htmlFor="skill">Skill</label>
            <input
              id="skill"
              name="skill"
              maxLength={50}
              defaultValue={params.get('skill') ?? ''}
            />
          </div>
          <button>Search</button>
        </form>
        {!items ? (
          <Status error={error} onRetry={reload} />
        ) : items.length === 0 ? (
          <p>
            {isFiltered ? (
              <>
                No team matches this search. <Link to="/teams">Show every team</Link>
              </>
            ) : (
              'No team is looking for people right now. Start one and others can ask to join.'
            )}
          </p>
        ) : (
          <ul className="people">
            {items.map((team) => (
              <TeamCard key={team.id} team={team} />
            ))}
          </ul>
        )}
        <Pager page={page} hasNext={hasNext} />
      </section>
    </main>
  )
}
