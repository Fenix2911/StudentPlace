/** Form values with blanks turned into null, which clears the field. */
export function readForm(form: HTMLFormElement): Record<string, unknown> {
  return Object.fromEntries(
    [...new FormData(form)].map(([name, value]) => [name, String(value).trim() || null]),
  )
}
