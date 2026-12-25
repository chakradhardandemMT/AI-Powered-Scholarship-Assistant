import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { api, post } from './api'

type User = { email: string; role: string }
type AuthValue = { user: User | null; loading: boolean; login: (email: string, password: string) => Promise<void>; register: (email: string, password: string) => Promise<void>; logout: () => Promise<void> }
const AuthContext = createContext<AuthValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  useEffect(() => { api<User>('/auth/me').then(setUser).catch(() => setUser(null)).finally(() => setLoading(false)) }, [])
  const value = useMemo<AuthValue>(() => ({
    user, loading,
    async login(email, password) { setUser(await post<User>('/auth/login', { email, password })) },
    async register(email, password) { setUser(await post<User>('/auth/register', { email, password })) },
    async logout() {
      try { await post('/auth/logout') } finally { setUser(null) }
    },
  }), [user, loading])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be inside AuthProvider')
  return value
}
