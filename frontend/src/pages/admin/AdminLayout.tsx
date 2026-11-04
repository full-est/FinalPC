import { NavLink, Outlet } from 'react-router-dom'
import { Icon, type IconName } from '../../components/Icon'
import '../../styles/catalog.css'
import '../../styles/builds.css'
import '../../styles/cart.css'
import '../../styles/admin.css'

const LINKS: { to: string; label: string; icon: IconName; end?: boolean }[] = [
  { to: '/admin', label: 'Обзор', icon: 'list', end: true },
  { to: '/admin/orders', label: 'Заказы', icon: 'package' },
  { to: '/admin/components', label: 'Комплектующие', icon: 'cpu' },
  { to: '/admin/builds', label: 'Готовые сборки', icon: 'box' },
  { to: '/admin/categories', label: 'Категории', icon: 'filter' },
  { to: '/admin/users', label: 'Пользователи', icon: 'user' },
]

export default function AdminLayout() {
  return (
    <div className="container page">
      <div className="admin">
        <nav className="card admin-nav" aria-label="Разделы админки">
          <div className="admin-nav-title">Администрирование</div>
          {LINKS.map(l => (
            <NavLink key={l.to} to={l.to} end={l.end} className={({ isActive }) => `admin-link ${isActive ? 'active' : ''}`}>
              <Icon name={l.icon} size={18} /> {l.label}
            </NavLink>
          ))}
        </nav>
        <div className="admin-content"><Outlet /></div>
      </div>
    </div>
  )
}
