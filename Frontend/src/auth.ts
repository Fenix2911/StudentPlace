import { createContext, useContext } from 'react'
import type { Account } from './api'

export interface Auth {
  account: Account | null
  signIn: (email: string, password: string) => Promise<void>
  signOut: () => void
  setAccount: (account: Account) => void
}

export const AuthContext = createContext<Auth | null>(null)

export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth must be used inside AuthProvider')
  return auth
}
