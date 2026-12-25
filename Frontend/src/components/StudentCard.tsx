import type { ReactNode } from 'react'
import type { StudentPublic } from '../api'
import { SkillTabs } from './SkillTabs'

interface Props {
  student: StudentPublic
  email?: string | null
  /** Skills to highlight, such as those a notice asks for */
  highlight?: string[]
  children?: ReactNode
}

const LINKS = [
  ['github_url', 'GitHub'],
  ['linkedin_url', 'LinkedIn'],
  ['portfolio_url', 'Portfolio'],
] as const

export function StudentCard({ student, email, highlight = [], children }: Props) {
  const studies = [
    student.field_of_study,
    student.graduation_year && `graduating ${student.graduation_year}`,
  ]
    .filter(Boolean)
    .join(', ')
  const links = LINKS.filter(([key]) => student[key])
  return (
    <li className="person">
      <div className="person-sheet">
        <h3>
          {student.first_name} {student.last_name}
        </h3>
        {studies && <p>{studies}</p>}
        {(email || links.length > 0) && (
          <p className="actions">
            {email && <a href={`mailto:${email}`}>{email}</a>}
            {links.map(([key, label]) => (
              <a key={key} href={student[key]!} target="_blank" rel="noreferrer">
                {label}
              </a>
            ))}
          </p>
        )}
        {student.bio && <p className="prose">{student.bio}</p>}
        {children}
      </div>
      <SkillTabs skills={student.skills} owned={highlight} label="Skills" ownedNote="needed" />
    </li>
  )
}
