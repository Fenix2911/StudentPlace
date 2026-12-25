import type { ApplicationStatus, Opportunity, OpportunityType } from './api'

export const OPPORTUNITY_TYPES: Record<OpportunityType, string> = {
  internship: 'Internship',
  part_time: 'Part-time job',
  full_time: 'Full-time job',
  project: 'Project',
  cofounder: 'Co-founder',
}

export const APPLICATION_STATUSES: Record<ApplicationStatus, string> = {
  submitted: 'Sent',
  reviewing: 'In review',
  accepted: 'Accepted',
  rejected: 'Not selected',
  withdrawn: 'Withdrawn',
}

const DATE = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'long', year: 'numeric' })
const PLAIN_DATE = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
  timeZone: 'UTC',
})

/** Format a moment in time in the reader's own time zone. */
export const formatDate = (iso: string) => DATE.format(new Date(iso))

/** Format a calendar date (YYYY-MM-DD), which is the same day everywhere. */
export const formatPlainDate = (date: string) => PLAIN_DATE.format(new Date(date))

export function formatPlace({ location, is_remote }: Opportunity): string | null {
  if (location && is_remote) return `${location} or remote`
  return location ?? (is_remote ? 'Remote' : null)
}

const DATE_TIME = new Intl.DateTimeFormat('en-GB', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

/** For example "Friday 1 January 2027, 18:00–20:00", in the reader's time zone. */
export const formatDateTimeRange = (start: string, end: string) =>
  DATE_TIME.formatRange(new Date(start), new Date(end))

export const formatDay = (iso: string) =>
  new Intl.DateTimeFormat('en-GB', { day: 'numeric' }).format(new Date(iso))

export const formatMonth = (iso: string) =>
  new Intl.DateTimeFormat('en-GB', { month: 'short' }).format(new Date(iso))

/** Convert a UTC timestamp to the local value a datetime-local input expects. */
export function toLocalInput(iso: string): string {
  const date = new Date(iso)
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
  return local.toISOString().slice(0, 16)
}

export const formatTime = (iso: string) =>
  new Intl.DateTimeFormat('en-GB', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(iso))
