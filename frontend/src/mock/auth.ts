import { ApiError } from '../api/errors'
import type { TokenPair, User } from '../api/types'
import { db, type UserRecord } from './db'

/** Токены мок-API: "mock-access.<id>.<expiresAt>" / "mock-refresh.<id>" — настоящий бэкенд выдаёт JWT. */
const ACCESS_TTL_MS = 30 * 60 * 1000

export function issueTokens(user: UserRecord): TokenPair {
  return {
    access_token: `mock-access.${user.id}.${Date.now() + ACCESS_TTL_MS}`,
    refresh_token: `mock-refresh.${user.id}`,
    token_type: 'bearer',
  }
}

export function publicUser({ password: _password, ...user }: UserRecord): User { return user }

function parse(token: string | null, kind: 'access' | 'refresh'): UserRecord | null {
  if (!token) return null
  const [prefix, id, exp] = token.split('.')
  if (prefix !== `mock-${kind}`) return null
  if (kind === 'access' && Number(exp) < Date.now()) return null
  return db.users.find(u => u.id === Number(id)) ?? null
}

export function userFromRefresh(token: string | null) { return parse(token, 'refresh') }

/** Пользователь по access-токену или 401 — как зависимость get_current_user на бэкенде. */
export function requireUser(token: string | null): UserRecord {
  const user = parse(token, 'access')
  if (!user) throw new ApiError(401, 'Требуется авторизация', 'not_authenticated')
  if (!user.is_active) throw new ApiError(403, 'Аккаунт заблокирован', 'permission_denied')
  return user
}

export function optionalUser(token: string | null): UserRecord | null {
  return parse(token, 'access')
}

export function requireAdmin(token: string | null): UserRecord {
  const user = requireUser(token)
  if (user.role !== 'admin') throw new ApiError(403, 'Недостаточно прав', 'permission_denied')
  return user
}
