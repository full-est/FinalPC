import { useState } from 'react'
import { api } from '../../api'
import { Icon } from '../../components/Icon'
import { useToast } from '../../components/Toast'
import { PageHead } from '../../components/ui'
import { useAuth } from '../../hooks/useAuth'
import { formatDate } from '../../lib/format'

export default function Profile() {
  const { user, setUser } = useAuth()
  const toast = useToast()
  const [name, setName] = useState(user?.full_name ?? '')
  const [phone, setPhone] = useState(user?.phone ?? '')
  const [saving, setSaving] = useState(false)

  const [pw, setPw] = useState({ current: '', next: '', repeat: '' })
  const [pwError, setPwError] = useState<string | null>(null)
  const [pwBusy, setPwBusy] = useState(false)

  if (!user) return null

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try { setUser(await api.updateMe({ full_name: name.trim() || null, phone: phone.trim() || null })); toast('Профиль сохранён') }
    catch (err) { toast(err instanceof Error ? err.message : 'Не удалось сохранить', 'error') }
    finally { setSaving(false) }
  }

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    if (pw.next.length < 8) return setPwError('Новый пароль — не короче 8 символов')
    if (pw.next !== pw.repeat) return setPwError('Пароли не совпадают')
    setPwBusy(true); setPwError(null)
    try { await api.changePassword(pw.current, pw.next); setPw({ current: '', next: '', repeat: '' }); toast('Пароль изменён') }
    catch (err) { setPwError(err instanceof Error ? err.message : 'Не удалось изменить пароль') }
    finally { setPwBusy(false) }
  }

  const dirty = name !== (user.full_name ?? '') || phone !== (user.phone ?? '')

  return (
    <>
      <PageHead title="Профиль" text={`Аккаунт создан ${formatDate(user.created_at)}`} />
      <div className="account-grid">
        <form className="card stack" onSubmit={saveProfile}>
          <h3>Личные данные</h3>
          <div className="field"><label htmlFor="p-email">Email</label><input id="p-email" className="input" value={user.email} disabled /></div>
          <div className="field"><label htmlFor="p-name">Имя</label><input id="p-name" className="input" value={name} onChange={e => setName(e.target.value)} /></div>
          <div className="field"><label htmlFor="p-phone">Телефон</label><input id="p-phone" className="input" type="tel" value={phone} onChange={e => setPhone(e.target.value)} /></div>
          <button className="btn btn-primary" disabled={!dirty || saving}>{saving ? 'Сохраняем…' : 'Сохранить'}</button>
        </form>

        <form className="card stack" onSubmit={changePassword}>
          <h3>Смена пароля</h3>
          <div className="field"><label htmlFor="pw-cur">Текущий пароль</label><input id="pw-cur" className="input" type="password" autoComplete="current-password" value={pw.current} onChange={e => setPw({ ...pw, current: e.target.value })} /></div>
          <div className="field"><label htmlFor="pw-new">Новый пароль</label><input id="pw-new" className="input" type="password" autoComplete="new-password" value={pw.next} onChange={e => setPw({ ...pw, next: e.target.value })} /></div>
          <div className="field"><label htmlFor="pw-rep">Повторите новый пароль</label><input id="pw-rep" className="input" type="password" autoComplete="new-password" value={pw.repeat} onChange={e => setPw({ ...pw, repeat: e.target.value })} /></div>
          {pwError && <div className="notice notice-error"><Icon name="alert" size={18} /> {pwError}</div>}
          <button className="btn" disabled={!pw.current || !pw.next || pwBusy}>{pwBusy ? 'Меняем…' : 'Изменить пароль'}</button>
        </form>
      </div>
    </>
  )
}
