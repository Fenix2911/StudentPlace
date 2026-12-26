import { useId, useState, type KeyboardEvent } from 'react'
import { useApi } from '../hooks'

interface Props {
  label: string
  hint?: string
  value: string[]
  onChange: (skills: string[]) => void
}

export function SkillInput({ label, hint, value, onChange }: Props) {
  const id = useId()
  const [text, setText] = useState('')
  const query = text.trim()
  const { data: suggestions } = useApi<string[]>(
    query ? `/skills/?q=${encodeURIComponent(query)}` : null,
  )

  function add() {
    const known = new Set(value.map((skill) => skill.toLowerCase()))
    const added = text
      .split(',')
      .map((skill) => skill.trim())
      .filter((skill) => skill && !known.has(skill.toLowerCase()))
    if (added.length) onChange([...value, ...added])
    setText('')
  }

  function onKeyDown(event: KeyboardEvent) {
    if (event.key === 'Enter' || event.key === ',') {
      // With nothing typed, Enter submits the form as usual
      if (query) event.preventDefault()
      add()
    } else if (event.key === 'Backspace' && text === '') {
      onChange(value.slice(0, -1))
    }
  }

  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className="skill-input">
        {value.map((skill) => (
          <button
            key={skill}
            type="button"
            className="skill"
            aria-label={`Remove ${skill}`}
            onClick={() => onChange(value.filter((other) => other !== skill))}
          >
            {skill} <span aria-hidden="true">×</span>
          </button>
        ))}
        <input
          id={id}
          list={`${id}-list`}
          aria-describedby={`${id}-hint`}
          maxLength={50}
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={onKeyDown}
          onBlur={add}
        />
        <datalist id={`${id}-list`}>
          {suggestions?.map((skill) => (
            <option key={skill} value={skill} />
          ))}
        </datalist>
      </div>
      <p className="hint" id={`${id}-hint`}>
        {hint ?? 'Press Enter after each one.'}
      </p>
    </div>
  )
}
