import { useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router'
import { api, type Opportunity } from '../api'
import { useAuth } from '../auth'
import { Field, TextAreaField } from '../components/Field'
import { SkillInput } from '../components/SkillInput'
import { Status } from '../components/Status'
import { OPPORTUNITY_TYPES } from '../format'
import { readForm } from '../forms'
import { useAction, useApi } from '../hooks'

function NoticeForm({ opportunity }: { opportunity?: Opportunity }) {
  const navigate = useNavigate()
  const [skills, setSkills] = useState(opportunity?.skills ?? [])
  const { run, busy, error } = useAction(async (fields: Record<string, unknown>) => {
    const saved = await api<Opportunity>(
      opportunity ? `/opportunities/${opportunity.id}` : '/opportunities/',
      { method: opportunity ? 'PATCH' : 'POST', body: fields },
    )
    navigate(`/notices/${saved.id}`)
  })

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = readForm(event.currentTarget)
    void run({ ...fields, is_remote: fields.is_remote === 'on', skills })
  }

  return (
    <form onSubmit={onSubmit}>
      <Field
        label="Title"
        name="title"
        maxLength={140}
        defaultValue={opportunity?.title}
        required
      />
      <div className="field">
        <label htmlFor="type">Type</label>
        <select id="type" name="type" defaultValue={opportunity?.type ?? 'internship'}>
          {Object.entries(OPPORTUNITY_TYPES).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      <TextAreaField
        label="Description"
        name="description"
        maxLength={5000}
        hint="What the student will do, and what they will get out of it"
        defaultValue={opportunity?.description}
        required
      />
      <SkillInput
        label="Skills needed"
        hint="Students with these skills see this notice first. Press Enter after each one."
        value={skills}
        onChange={setSkills}
      />
      <div className="columns">
        <Field
          label="Pay"
          name="compensation"
          maxLength={100}
          hint="For example 40 PLN/h, or equity"
          defaultValue={opportunity?.compensation ?? ''}
        />
        <Field
          label="Apply by"
          name="deadline"
          type="date"
          hint="Leave empty for no deadline"
          defaultValue={opportunity?.deadline ?? ''}
        />
      </div>
      <Field
        label="Location"
        name="location"
        maxLength={255}
        defaultValue={opportunity?.location ?? ''}
      />
      <label className="checkbox">
        <input type="checkbox" name="is_remote" defaultChecked={opportunity?.is_remote} />
        Can be done remotely
      </label>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button disabled={busy}>{opportunity ? 'Save changes' : 'Post notice'}</button>
    </form>
  )
}

export function NewNoticePage() {
  return (
    <main className="page narrow">
      <h1>Post a notice</h1>
      <NoticeForm />
    </main>
  )
}

export function EditNoticePage() {
  const { id } = useParams()
  const { account } = useAuth()
  const { data, error, reload } = useApi<Opportunity>(`/opportunities/${id}`)
  const isOwn = data?.startup.id === account?.id
  return (
    <main className="page narrow">
      <h1>Edit notice</h1>
      {!data ? (
        <Status error={error} onRetry={reload} />
      ) : isOwn ? (
        <NoticeForm opportunity={data} />
      ) : (
        <p>This notice belongs to another startup.</p>
      )}
    </main>
  )
}
