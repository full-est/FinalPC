import type { ReactNode } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { EmptyState, Spinner } from './ui'

/** Защита маршрутов на клиенте. Настоящую проверку прав всё равно делает бэкенд (401/403). */
export function RequireAuth({ admin = false, children }: { admin?: boolean; children: ReactNode }) {
  const { user, ready, isAdmin } = useAuth()
  const location = useLocation()

  if (!ready) return <div className="container page"><Spinner /></div>
  if (!user) return <Navigate to={`/login?next=${encodeURIComponent(location.pathname + location.search)}`} replace />
  if (admin && !isAdmin) {
    return (
      <div className="container page">
        <EmptyState icon="shield" title="Недостаточно прав" text="Этот раздел доступен только администраторам магазина."
          action={<Link to="/" className="btn btn-primary">На главную</Link>} />
      </div>
    )
  }
  return <>{children}</>
}
