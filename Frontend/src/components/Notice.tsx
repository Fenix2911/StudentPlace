import { Link } from 'react-router'
import type { Opportunity } from '../api'
import { useAuth } from '../auth'
import { formatPlainDate, formatPlace, OPPORTUNITY_TYPES } from '../format'
import { SkillTabs } from './SkillTabs'
import { StartupName } from './StartupName'

export function Notice({ opportunity }: { opportunity: Opportunity }) {
  const { account } = useAuth()
  const place = formatPlace(opportunity)
  return (
    <article className="notice" data-type={opportunity.type}>
      <div className="notice-sheet">
        <p>{OPPORTUNITY_TYPES[opportunity.type]}</p>
        <h3>
          <Link to={`/opportunities/${opportunity.id}`}>{opportunity.title}</Link>
        </h3>
        <p>
          <StartupName startup={opportunity.startup} />
        </p>
        <ul className="notice-facts">
          {place && <li>{place}</li>}
          {opportunity.compensation && <li>{opportunity.compensation}</li>}
          {opportunity.deadline && <li>Apply by {formatPlainDate(opportunity.deadline)}</li>}
        </ul>
      </div>
      <SkillTabs
        skills={opportunity.skills}
        owned={account?.role === 'student' ? account.skills : undefined}
      />
    </article>
  )
}
