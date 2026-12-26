const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'
const TOKEN_KEY = 'studentplace.token'

export interface University {
  id: string
  name: string
  code: string
  domain: string
}

export interface StudentPublic {
  id: string
  first_name: string
  last_name: string
  university_id: string
  bio: string | null
  field_of_study: string | null
  graduation_year: number | null
  github_url: string | null
  linkedin_url: string | null
  portfolio_url: string | null
  skills: string[]
}

export interface StudentAccount extends StudentPublic {
  role: 'student'
  email: string
  is_discoverable: boolean
}

export interface StartupSummary {
  id: string
  name: string
  is_verified: boolean
}

export interface StartupPublic extends StartupSummary {
  tagline: string | null
  description: string | null
  industry: string | null
  location: string | null
  website: string | null
}

export interface StartupAccount extends StartupPublic {
  role: 'startup'
  email: string
}

export type Account = StudentAccount | StartupAccount

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export const token = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (value: string) => localStorage.setItem(TOKEN_KEY, value),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

/** Fired when the server no longer accepts our token, so the app can sign out. */
export const SESSION_EXPIRED = 'studentplace:session-expired'

/** Fired after messages are marked as read, so unread counts can update. */
export const MESSAGES_READ = 'studentplace:messages-read'

type ValidationIssue = { loc: (string | number)[]; msg: string }

function describeError(status: number, body: unknown): string {
  const detail = (body as { detail?: string | ValidationIssue[] } | null)?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map(({ loc, msg }) => {
        const field = String(loc.at(-1)).replaceAll('_', ' ')
        return `${field[0].toUpperCase()}${field.slice(1)}: ${msg}`
      })
      .join('. ')
  }
  return `The server could not handle this request (error ${status}).`
}

export async function api<T>(
  path: string,
  options: { method?: string; body?: unknown; signal?: AbortSignal } = {},
): Promise<T> {
  const headers: Record<string, string> = {}
  const currentToken = token.get()
  if (currentToken) headers.Authorization = `Bearer ${currentToken}`
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'

  let response: Response
  try {
    response = await fetch(`${API_URL}/api/v1${path}`, {
      method: options.method ?? 'GET',
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: options.signal,
    })
  } catch (error) {
    if (options.signal?.aborted) throw error
    throw new ApiError(0, 'Could not reach the server. Check your connection and try again.')
  }

  if (response.status === 204) return undefined as T
  const body: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401 && currentToken) {
      window.dispatchEvent(new Event(SESSION_EXPIRED))
    }
    throw new ApiError(response.status, describeError(response.status, body))
  }
  return body as T
}

export type OpportunityType =
  | 'internship'
  | 'part_time'
  | 'full_time'
  | 'project'
  | 'cofounder'

export interface Opportunity {
  id: string
  startup: StartupSummary
  title: string
  description: string
  type: OpportunityType
  status: 'open' | 'closed'
  location: string | null
  is_remote: boolean
  compensation: string | null
  deadline: string | null
  accepts_applications: boolean
  skills: string[]
  created_at: string
}

export interface OpportunityMatch {
  opportunity: Opportunity
  matched_skills: string[]
}

export type ApplicationStatus =
  | 'submitted'
  | 'reviewing'
  | 'accepted'
  | 'rejected'
  | 'withdrawn'

export interface Application {
  id: string
  opportunity: Opportunity
  student: StudentPublic & { email: string }
  cover_letter: string | null
  status: ApplicationStatus
  created_at: string
  updated_at: string
}

export interface StudentMatch {
  student: StudentPublic
  matched_skills: string[]
}

export interface EventItem {
  id: string
  startup: StartupSummary
  name: string
  description: string
  start_time: string
  end_time: string
  location: string | null
  capacity: number | null
  attendee_count: number
}

export interface Message {
  id: string
  sender: Account['role']
  body: string
  created_at: string
  read_at: string | null
}

export interface Conversation {
  application: Application
  last_message: Message
  unread_count: number
}

export interface TeamMember {
  student: StudentPublic
  status: 'requested' | 'member'
  email: string | null
}

export interface Team {
  id: string
  owner_id: string
  name: string
  description: string
  is_recruiting: boolean
  wanted_skills: string[]
  members: TeamMember[]
  created_at: string
}
