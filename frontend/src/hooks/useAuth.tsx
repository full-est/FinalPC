import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { api } from '../api'
import { storageKey } from '../api/client'
import { setRefreshHandler, setTokenGetter } from '../api/client'
import type { TokenPair, User } from '../api/types'

interface Tokens { access: string; refresh: string }

interface AuthContextValue {
  user: User | null
  /** false, пока восстанавливается сессия из localStorage — до этого нельзя решать, пускать ли на защищённую страницу. */
  ready: boolean
  isAdmin: boolean
  login: (email: string, password: string) => Promise<User>
  register: (data: { email: string; password: string; full_name?: string; phone?: string }) => Promise<User>
  logout: () => void
  setUser: (user: User) => void
}

const KEY = storageKey('auth')
const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth вне AuthProvider')
  return ctx
}

function readTokens(): Tokens | null {
  try {
    const t = JSON.parse(localStorage.getItem(KEY) ?? 'null')
    return t?.access && t?.refresh ? t : null
  } catch { return null }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const tokens = useRef<Tokens | null>(readTokens())
  const refreshing = useRef<Promise<string | null> | null>(null)
  const [user, setUser] = useState<User | null>(null)
  const [ready, setReady] = useState(!tokens.current)

  const store = useCallback((pair: TokenPair | null) => {
    tokens.current = pair ? { access: pair.access_token, refresh: pair.refresh_token } : null
    try {
      if (tokens.current) localStorage.setItem(KEY, JSON.stringify(tokens.current)); else localStorage.removeItem(KEY)
    } catch { /* сессия проживёт до перезагрузки */ }
  }, [])

  const logout = useCallback(() => { store(null); setUser(null) }, [store])

  // регистрируем в HTTP-клиенте: откуда брать токен и как обновлять его по 401
  setTokenGetter(() => tokens.current?.access ?? null)
  setRefreshHandler(() => {
    if (!tokens.current) return Promise.resolve(null)
    refreshing.current ??= api.refresh(tokens.current.refresh)
      .then(pair => { store(pair); return pair.access_token })
      .catch(() => { logout(); return null })
      .finally(() => { refreshing.current = null })
    return refreshing.current
  })

  useEffect(() => {
    if (!tokens.current) return
    api.me().then(setUser).catch(() => logout()).finally(() => setReady(true))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    store(await api.login(email, password))
    try {
      const me = await api.me()
      setUser(me)
      return me
    } catch (e) { logout(); throw e }
  }, [store, logout])

  const register = useCallback(async (data: { email: string; password: string; full_name?: string; phone?: string }) => {
    store(await api.register(data))
    try {
      const me = await api.me()
      setUser(me)
      return me
    } catch (e) { logout(); throw e }
  }, [store, logout])

  const value = useMemo<AuthContextValue>(() => ({
    user, ready, isAdmin: user?.role === 'admin', login, register, logout, setUser,
  }), [user, ready, login, register, logout])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
