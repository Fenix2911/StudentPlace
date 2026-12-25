import { useState, type FormEvent, type ReactNode } from 'react'
import { api, type Account, type StartupAccount, type StudentAccount } from '../api'
import { useAuth } from '../auth'
import { Field, TextAreaField } from '../components/Field'
import { SkillInput } from '../components/SkillInput'
import { useAction } from '../hooks'

/** Form values with blanks turned into null, which clears the field. */
function readForm(form: HTMLFormElement): Record<string, unknown> {
  return Object.fromEntries(
    [...new FormData(form)].map(([name, value]) => [name, String(value).trim() || null]),
  )
}

function ProfileForm({
  path,
  extra,
  children,
}: {
  path: string
  extra?: () => Record<string, unknown>
  children: ReactNode
}) {
  const { setAccount } = useAuth()
  const [saved, setSaved] = useState(false)
  const { run, busy, error } = useAction(async (fields: Record<string, unknown>) => {
    setAccount(await api<Account>(path, { method: 'PATCH', body: fields }))
    setSaved(true)
  })

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void run({ ...readForm(event.currentTarget), ...extra?.() })
  }

  return (
    <form onSubmit={onSubmit} onChange={() => setSaved(false)}>
      {children}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button disabled={busy}>Save changes</button>
      <span role="status">{saved && !busy && !error && 'Changes saved'}</span>
    </form>
  )
}

function StudentProfile({ student }: { student: StudentAccount }) {
  const [skills, setSkills] = useState(student.skills)
  const [isDiscoverable, setIsDiscoverable] = useState(student.is_discoverable)
  return (
    <ProfileForm
      path="/students/me"
      extra={() => ({ skills, is_discoverable: isDiscoverable })}
    >
      <div className="columns">
        <Field label="First name" name="first_name" defaultValue={student.first_name} required />
        <Field label="Last name" name="last_name" defaultValue={student.last_name} required />
      </div>
      <SkillInput
        label="Skills"
        hint="Used to match you with opportunities. Press Enter after each one."
        value={skills}
        onChange={setSkills}
      />
      <TextAreaField
        label="About you"
        name="bio"
        maxLength={5000}
        defaultValue={student.bio ?? ''}
      />
      <div className="columns">
        <Field
          label="Field of study"
          name="field_of_study"
          defaultValue={student.field_of_study ?? ''}
        />
        <Field
          label="Graduation year"
          name="graduation_year"
          type="number"
          min={1950}
          max={2100}
          defaultValue={student.graduation_year ?? ''}
        />
      </div>
      {(['github', 'linkedin', 'portfolio'] as const).map((site) => (
        <Field
          key={site}
          label={{ github: 'GitHub', linkedin: 'LinkedIn', portfolio: 'Portfolio' }[site]}
          name={`${site}_url`}
          type="url"
          placeholder="https://"
          defaultValue={student[`${site}_url`] ?? ''}
        />
      ))}
      <label className="checkbox">
        <input
          type="checkbox"
          checked={isDiscoverable}
          onChange={(event) => setIsDiscoverable(event.target.checked)}
        />
        <span>
          Let startups find me
          <span className="hint">
            Startups can see this profile, without your email, when your skills match.
          </span>
        </span>
      </label>
    </ProfileForm>
  )
}

function StartupProfile({ startup }: { startup: StartupAccount }) {
  return (
    <ProfileForm path="/startups/me">
      <Field label="Startup name" name="name" defaultValue={startup.name} required />
      <Field
        label="Tagline"
        name="tagline"
        maxLength={140}
        hint="What you do, in one sentence"
        defaultValue={startup.tagline ?? ''}
      />
      <TextAreaField
        label="Description"
        name="description"
        maxLength={5000}
        defaultValue={startup.description ?? ''}
      />
      <div className="columns">
        <Field
          label="Industry"
          name="industry"
          maxLength={100}
          defaultValue={startup.industry ?? ''}
        />
        <Field label="Location" name="location" defaultValue={startup.location ?? ''} />
      </div>
      <Field
        label="Website"
        name="website"
        type="url"
        placeholder="https://"
        defaultValue={startup.website ?? ''}
      />
    </ProfileForm>
  )
}

function PasswordForm() {
  const [changed, setChanged] = useState(false)
  const { run, busy, error } = useAction(async (form: HTMLFormElement) => {
    setChanged(false)
    await api('/auth/change-password', {
      method: 'POST',
      body: Object.fromEntries(new FormData(form)),
    })
    form.reset()
    setChanged(true)
  })
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault()
        void run(event.currentTarget)
      }}
    >
      <Field
        label="Current password"
        name="current_password"
        type="password"
        autoComplete="current-password"
        required
      />
      <Field
        label="New password"
        name="new_password"
        type="password"
        autoComplete="new-password"
        minLength={8}
        maxLength={128}
        required
      />
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button className="secondary" disabled={busy}>
        Change password
      </button>
      <span role="status">{changed && 'Password changed'}</span>
    </form>
  )
}

function DeleteAccount({ path }: { path: string }) {
  const { signOut } = useAuth()
  const { run, busy, error } = useAction(async () => {
    if (!window.confirm('Delete your account and everything in it? This cannot be undone.')) return
    await api(path, { method: 'DELETE' })
    signOut()
  })
  return (
    <>
      <p>This removes your account and everything in it for good.</p>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button type="button" className="danger" disabled={busy} onClick={() => void run()}>
        Delete account
      </button>
    </>
  )
}

export function ProfilePage() {
  const { account } = useAuth()
  if (!account) return null
  return (
    <main className="page narrow">
      <h1>Your profile</h1>
      <p>Signed in as {account.email}</p>
      {account.role === 'student' ? (
        <StudentProfile student={account} />
      ) : (
        <StartupProfile startup={account} />
      )}
      <h2>Password</h2>
      <PasswordForm />
      <h2>Delete account</h2>
      <DeleteAccount path={account.role === 'student' ? '/students/me' : '/startups/me'} />
    </main>
  )
}
