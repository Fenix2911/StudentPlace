import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router'
import type { Account } from '../api'
import { useAuth } from '../auth'

/** Show children only to signed-in people, optionally only to one role. */
export function Require({ role, children }: { role?: Account['role']; children: ReactNode }) {
  const { account } = useAuth()
  const location = useLocation()
  if (!account) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  if (role && account.role !== role) return <Navigate to="/" replace />
  return children
}
