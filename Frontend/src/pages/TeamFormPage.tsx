import { useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router'
import { api, type Team } from '../api'
import { useAuth } from '../auth'
import { Field, TextAreaField } from '../components/Field'
import { SkillInput } from '../components/SkillInput'
import { Status } from '../components/Status'
import { readForm } from '../forms'
import { useAction, useApi } from '../hooks'

function TeamForm({ team }: { team?: Team }) {
  const navigate = useNavigate()
  const [skills, setSkills] = useState(team?.wanted_skills ?? [])
  const { run, busy, error } = useAction(async (fields: Record<string, unknown>) => {
    const saved = await api<Team>(team ? `/teams/${team.id}` : '/teams/', {
      method: team ? 'PATCH' : 'POST',
      body: fields,
    })
    navigate(`/teams/${saved.id}`)
  })

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const { is_recruiting, ...fields } = readForm(event.currentTarget)
    void run({
      ...fields,
      wanted_skills: skills,
      ...(team && { is_recruiting: is_recruiting === 'on' }),
    })
  }

  return (
    <form onSubmit={onSubmit}>
      <Field label="Name" name="name" maxLength={140} defaultValue={team?.name} required />
      <TextAreaField
        label="Description"
        name="description"
        maxLength={5000}
        hint="What you want to build, and who you are looking for"
        defaultValue={team?.description}
        required
      />
      <SkillInput label="Skills you need" value={skills} onChange={setSkills} />
      {team && (
        <label className="checkbox">
          <input type="checkbox" name="is_recruiting" defaultChecked={team.is_recruiting} />
          Looking for new members
        </label>
      )}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button disabled={busy}>{team ? 'Save changes' : 'Start team'}</button>
    </form>
  )
}

export function NewTeamPage() {
  return (
    <main className="page narrow">
      <h1>Start a team</h1>
      <TeamForm />
    </main>
  )
}

export function EditTeamPage() {
  const { id } = useParams()
  const { account } = useAuth()
  const { data, error, reload } = useApi<Team>(`/teams/${id}`)
  return (
    <main className="page narrow">
      <h1>Edit team</h1>
      {!data ? (
        <Status error={error} onRetry={reload} />
      ) : data.owner_id === account?.id ? (
        <TeamForm team={data} />
      ) : (
        <p>Only the team owner can edit it.</p>
      )}
    </main>
  )
}
