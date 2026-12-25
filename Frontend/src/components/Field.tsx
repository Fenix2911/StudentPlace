import {
  useId,
  type InputHTMLAttributes,
  type ReactNode,
  type TextareaHTMLAttributes,
} from 'react'

interface Labelled {
  label: string
  hint?: string
}

function FieldFrame({
  id,
  label,
  hint,
  children,
}: Labelled & { id: string; children: ReactNode }) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children}
      {hint && (
        <p className="hint" id={`${id}-hint`}>
          {hint}
        </p>
      )}
    </div>
  )
}

export function Field({
  label,
  hint,
  ...props
}: Labelled & InputHTMLAttributes<HTMLInputElement>) {
  const id = useId()
  return (
    <FieldFrame id={id} label={label} hint={hint}>
      <input id={id} aria-describedby={hint && `${id}-hint`} {...props} />
    </FieldFrame>
  )
}

export function TextAreaField({
  label,
  hint,
  ...props
}: Labelled & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  const id = useId()
  return (
    <FieldFrame id={id} label={label} hint={hint}>
      <textarea id={id} rows={6} aria-describedby={hint && `${id}-hint`} {...props} />
    </FieldFrame>
  )
}
