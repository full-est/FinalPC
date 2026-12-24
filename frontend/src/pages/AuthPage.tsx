import { useState, type FormEvent } from 'react'
import { USE_MOCK } from '../api/client'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { Icon } from '../components/Icon'
import { useToast } from '../components/Toast'
import { Spinner } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import '../styles/auth.css'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/

/** Безопасный адрес возврата: только внутренние пути, чтобы нельзя было увести пользователя на чужой сайт. */
const safeNext = (next: string | null) => (next && next.startsWith('/') && !next.startsWith('//') ? next : '/')

export default function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const isLogin = mode === 'login'
  const { user, ready, login, register } = useAuth()
  const navigate = useNavigate()
  const toast = useToast()
  const next = safeNext(useSearchParams()[0].get('next'))

  const [f, setF] = useState({ full_name: '', phone: '', email: '', password: '', password2: '' })
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [serverError, setServerError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (!ready) return <div className="container page"><Spinner /></div>
  if (user && !busy) return <Navigate to={next} replace />

  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => {
    setF(prev => ({ ...prev, [k]: e.target.value }))
    setErrors(prev => ({ ...prev, [k]: '' }))
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    const errs: Record<string, string> = {}
    if (!EMAIL_RE.test(f.email.trim())) errs.email = 'Введите корректный email'
    if (f.password.length < (isLogin ? 1 : 8)) errs.password = isLogin ? 'Введите пароль' : 'Пароль — не короче 8 символов'
    if (!isLogin && f.password2 !== f.password) errs.password2 = 'Пароли не совпадают'
    setErrors(errs)
    if (Object.keys(errs).length) return

    setBusy(true); setServerError(null)
    try {
      if (isLogin) await login(f.email.trim(), f.password)
      else await register({ email: f.email.trim(), password: f.password, full_name: f.full_name.trim() || undefined, phone: f.phone.trim() || undefined })
      toast(isLogin ? 'Вы вошли в аккаунт' : 'Добро пожаловать в FinalPC!')
      navigate(next, { replace: true })
    } catch (err) {
      setServerError(err instanceof Error ? err.message : 'Не удалось выполнить вход')
      setBusy(false)
    }
  }

  const other = `${isLogin ? '/register' : '/login'}${next !== '/' ? `?next=${encodeURIComponent(next)}` : ''}`

  return (
    <div className="container page auth-wrap">
      <form className="card auth-card" onSubmit={submit} noValidate>
        <h1>{isLogin ? 'Вход' : 'Регистрация'}</h1>
        <p className="muted">{isLogin ? 'Войдите, чтобы видеть заказы и сохранять свои сборки.' : 'Создайте аккаунт — это займёт меньше минуты.'}</p>

        {!isLogin && (
          <div className="form-grid">
            <div className="field"><label htmlFor="full_name">Имя</label><input id="full_name" className="input" autoComplete="name" value={f.full_name} onChange={set('full_name')} /></div>
            <div className="field"><label htmlFor="phone">Телефон</label><input id="phone" className="input" type="tel" autoComplete="tel" placeholder="+7 900 123-45-67" value={f.phone} onChange={set('phone')} /></div>
          </div>
        )}
        <div className="field">
          <label htmlFor="email">Email</label>
          <input id="email" className="input" type="email" autoComplete="email" value={f.email} onChange={set('email')} aria-invalid={!!errors.email} />
          {errors.email && <span className="field-error">{errors.email}</span>}
        </div>
        <div className="field">
          <label htmlFor="password">Пароль</label>
          <input id="password" className="input" type="password" autoComplete={isLogin ? 'current-password' : 'new-password'} value={f.password} onChange={set('password')} aria-invalid={!!errors.password} />
          {errors.password && <span className="field-error">{errors.password}</span>}
        </div>
        {!isLogin && (
          <div className="field">
            <label htmlFor="password2">Повторите пароль</label>
            <input id="password2" className="input" type="password" autoComplete="new-password" value={f.password2} onChange={set('password2')} aria-invalid={!!errors.password2} />
            {errors.password2 && <span className="field-error">{errors.password2}</span>}
          </div>
        )}

        {serverError && <div className="notice notice-error"><Icon name="alert" size={18} /> {serverError}</div>}
        <button className="btn btn-primary btn-lg btn-block" disabled={busy}>{busy ? 'Подождите…' : isLogin ? 'Войти' : 'Создать аккаунт'}</button>
        <p className="muted auth-switch">
          {isLogin ? 'Нет аккаунта?' : 'Уже есть аккаунт?'} <Link to={other}>{isLogin ? 'Зарегистрироваться' : 'Войти'}</Link>
        </p>
        {isLogin && USE_MOCK && (
          <div className="demo-hint">
            <Icon name="info" size={16} />
            <span>Демо: <code>user@example.com</code> или администратор <code>admin@example.com</code>, пароль <code>password123</code></span>
          </div>
        )}
      </form>
    </div>
  )
}
