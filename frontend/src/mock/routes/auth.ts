import { ApiError } from '../../api/errors'
import { issueTokens, publicUser, requireAdmin, requireUser, userFromRefresh } from '../auth'
import { db, nextId, save } from '../db'
import { paginate, route } from '../router'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/

route('POST', '/auth/register', ({ body }) => {
  const email = String(body?.email ?? '').trim().toLowerCase()
  const password = String(body?.password ?? '')
  if (!EMAIL_RE.test(email)) throw new ApiError(422, 'Введите корректный email', 'validation_error')
  if (password.length < 8) throw new ApiError(422, 'Пароль должен быть не короче 8 символов', 'validation_error')
  if (db.users.some(u => u.email === email)) throw new ApiError(409, 'Пользователь с таким email уже зарегистрирован', 'already_exists')
  const user = {
    id: nextId('user'), email, password, full_name: body?.full_name?.trim() || null, phone: body?.phone?.trim() || null,
    role: 'user' as const, is_active: true, created_at: new Date().toISOString(),
  }
  db.users.push(user)
  save()
  return publicUser(user)
})

route('POST', '/auth/login', ({ body }) => {
  const user = db.users.find(u => u.email === String(body?.email ?? '').trim().toLowerCase())
  if (!user || user.password !== body?.password) throw new ApiError(401, 'Неверный email или пароль', 'not_authenticated')
  if (!user.is_active) throw new ApiError(403, 'Аккаунт заблокирован', 'permission_denied')
  return issueTokens(user)
})

route('POST', '/auth/refresh', ({ body }) => {
  const user = userFromRefresh(body?.refresh_token ?? null)
  if (!user || !user.is_active) throw new ApiError(401, 'Сессия истекла, войдите снова', 'not_authenticated')
  return issueTokens(user)
})

route('GET', '/users/me', ({ token }) => publicUser(requireUser(token)))

route('PATCH', '/users/me', ({ token, body }) => {
  const user = requireUser(token)
  if (body?.full_name !== undefined) user.full_name = String(body.full_name).trim() || null
  if (body?.phone !== undefined) user.phone = String(body.phone).trim() || null
  save()
  return publicUser(user)
})

route('POST', '/users/me/password', ({ token, body }) => {
  const user = requireUser(token)
  if (user.password !== body?.current_password) throw new ApiError(400, 'Текущий пароль указан неверно', 'business_rule_violation')
  if (String(body?.new_password ?? '').length < 8) throw new ApiError(422, 'Новый пароль — не короче 8 символов', 'validation_error')
  user.password = String(body.new_password)
  save()
  return null
})

/* ---------- Админка: пользователи ---------- */

route('GET', '/admin/users', ({ query }) => {
  const q = String(query.search ?? '').trim().toLowerCase()
  let list = [...db.users]
  if (query.role) list = list.filter(u => u.role === query.role)
  if (q) list = list.filter(u => `${u.email} ${u.full_name ?? ''}`.toLowerCase().includes(q))
  return paginate(list.sort((a, b) => a.id - b.id).map(publicUser), query, 15)
})

route('GET', '/admin/users/:id', ({ params }) => {
  const user = db.users.find(u => u.id === Number(params.id))
  if (!user) throw new ApiError(404, 'Пользователь не найден', 'not_found')
  return publicUser(user)
})

route('PATCH', '/admin/users/:id', ({ token, params, body }) => {
  const admin = requireAdmin(token)
  const user = db.users.find(u => u.id === Number(params.id))
  if (!user) throw new ApiError(404, 'Пользователь не найден', 'not_found')
  if (user.id === admin.id && ((body?.role && body.role !== 'admin') || body?.is_active === false)) {
    throw new ApiError(409, 'Нельзя разжаловать или заблокировать самого себя', 'conflict')
  }
  if (body?.role) user.role = body.role
  if (body?.is_active !== undefined) user.is_active = !!body.is_active
  save()
  return publicUser(user)
})
