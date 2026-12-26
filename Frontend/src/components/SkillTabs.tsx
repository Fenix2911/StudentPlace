interface Props {
  skills: string[]
  /** Skills to fill in */
  owned?: string[]
  label?: string
  /** What a filled-in tab means, for screen readers */
  ownedNote?: string
}

/** The tear-off strip: one tab per skill, filled in where it matches. */
export function SkillTabs({
  skills,
  owned = [],
  label = 'Skills needed',
  ownedNote = 'you have this',
}: Props) {
  if (skills.length === 0) return null
  const ownedKeys = new Set(owned.map((skill) => skill.toLowerCase()))
  return (
    <ul className="tabs" aria-label={label}>
      {skills.map((skill) => {
        const isOwned = ownedKeys.has(skill.toLowerCase())
        return (
          <li key={skill} className={isOwned ? 'owned' : undefined}>
            {skill}
            {isOwned && <span className="visually-hidden"> ({ownedNote})</span>}
          </li>
        )
      })}
    </ul>
  )
}
