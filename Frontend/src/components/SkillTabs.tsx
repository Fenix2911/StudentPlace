/** The tear-off strip: one tab per skill, filled in where the reader has it. */
export function SkillTabs({ skills, owned = [] }: { skills: string[]; owned?: string[] }) {
  if (skills.length === 0) return null
  const ownedKeys = new Set(owned.map((skill) => skill.toLowerCase()))
  return (
    <ul className="tabs" aria-label="Skills needed">
      {skills.map((skill) => {
        const isOwned = ownedKeys.has(skill.toLowerCase())
        return (
          <li key={skill} className={isOwned ? 'owned' : undefined}>
            {skill}
            {isOwned && <span className="visually-hidden"> (you have this)</span>}
          </li>
        )
      })}
    </ul>
  )
}
