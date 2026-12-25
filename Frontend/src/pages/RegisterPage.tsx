import { useState, type FormEvent } from 'react'
import { Link, Navigate, useSearchParams } from 'react-router'
import { api, type University } from '../api'
import { useAuth } from '../auth'
import { Field } from '../components/Field'
import { useAction, useApi } from '../hooks'

export function RegisterPage() {
  const { account, signIn } = useAuth()
  const [params, setParams] = useSearchParams()
  const isStartup = params.get('as') === 'startup'
  const universities = useApi<University[]>(isStartup ? null : '/university/')
  const [universityId, setUniversityId] = useState('')
  const domain = universities.data?.find(({ id }) => id === universityId)?.domain

  const { run, busy, error } = useAction(async (fields: Record<string, string>) => {
    await api(isStartup ? '/auth/register/startup' : '/auth/register', {
      method: 'POST',
      body: fields,
    })
    await signIn(fields.email, fields.password)
  })

  if (account) return <Navigate to="/profile" replace />

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void run(Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>)
  }

  return (
    <main className="page narrow">
      <h1>Create an account</h1>
      <div className="switch" role="group" aria-label="Account type">
        <button
          type="button"
          aria-pressed={!isStartup}
          onClick={() => setParams({}, { replace: true })}
        >
          I’m a student
        </button>
        <button
          type="button"
          aria-pressed={isStartup}
          onClick={() => setParams({ as: 'startup' }, { replace: true })}
        >
          We’re a startup
        </button>
      </div>
      <form onSubmit={onSubmit} key={isStartup ? 'startup' : 'student'}>
        {isStartup ? (
          <Field label="Startup name" name="name" maxLength={255} required />
        ) : (
          <>
            <div className="columns">
              <Field label="First name" name="first_name" autoComplete="given-name" required />
              <Field label="Last name" name="last_name" autoComplete="family-name" required />
            </div>
            <div className="field">
              <label htmlFor="university">University</label>
              <select
                id="university"
                name="university_id"
                required
                value={universityId}
                onChange={(event) => setUniversityId(event.target.value)}
              >
                <option value="" disabled>
                  Choose your university
                </option>
                {universities.data?.map(({ id, name }) => (
                  <option key={id} value={id}>
                    {name}
                  </option>
                ))}
              </select>
              {universities.error && <p className="error">{universities.error}</p>}
              {universities.data?.length === 0 && (
                <p className="hint">No universities have been added yet.</p>
              )}
            </div>
          </>
        )}
        <Field
          label={isStartup ? 'Email' : 'University email'}
          name="email"
          type="email"
          autoComplete="email"
          hint={domain && `An address ending in ${domain}`}
          required
        />
        <Field
          label="Password"
          name="password"
          type="password"
          autoComplete="new-password"
          minLength={8}
          maxLength={128}
          hint="At least 8 characters"
          required
        />
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button disabled={busy}>Create account</button>
      </form>
      <p>
        Already registered? <Link to="/login">Sign in</Link>
      </p>
    </main>
  )
}
