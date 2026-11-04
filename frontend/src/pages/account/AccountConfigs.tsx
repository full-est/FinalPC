import { Link } from 'react-router-dom'
import { api } from '../../api'
import { Icon } from '../../components/Icon'
import { useToast } from '../../components/Toast'
import { EmptyState, ErrorState, PageHead, Spinner } from '../../components/ui'
import { useCart } from '../../hooks/useCart'
import { useFetch } from '../../hooks/useFetch'
import { formatDate, formatPrice } from '../../lib/format'
import { buildSummary } from '../../lib/build'

export default function AccountConfigs() {
  const toast = useToast()
  const cart = useCart()
  const { data, error, reload } = useFetch(() => api.configurations(), [])

  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return <Spinner />

  const remove = async (id: number, name: string) => {
    if (!confirm(`Удалить сборку «${name}»?`)) return
    try { await api.deleteConfiguration(id); toast('Сборка удалена'); reload() } catch (e) { toast(e instanceof Error ? e.message : 'Ошибка', 'error') }
  }

  return (
    <>
      <PageHead title="Мои сборки" text="Конфигурации, которые вы сохранили или добавили в корзину из конфигуратора."
        actions={<Link to="/configurator" className="btn btn-primary"><Icon name="plus" size={18} /> Новая сборка</Link>} />
      {data.length === 0 ? (
        <EmptyState icon="wrench" title="Сохранённых сборок нет" text="Соберите ПК в конфигураторе и сохраните — он появится здесь."
          action={<Link to="/configurator" className="btn btn-primary">В конфигуратор</Link>} />
      ) : (
        <ul className="stack">
          {data.map(c => (
            <li key={c.id} className="card config-row">
              <div className="grow">
                <strong>{c.name}</strong>
                <div className="muted cell-sub">{formatDate(c.created_at)}</div>
                <dl className="bcard-specs" style={{ marginTop: 12 }}>
                  {buildSummary({ items: c.items } as never).map(s => <div key={s.label}><dt>{s.label}</dt><dd>{s.value}</dd></div>)}
                </dl>
              </div>
              <strong className="mono product-price" style={{ fontSize: '1.4rem' }}>{formatPrice(c.price)}</strong>
              <div className="stack" style={{ gap: 8 }}>
                <button className="btn btn-sm btn-primary" onClick={() => cart.add({ type: 'build', item: { ...c, slug: null, description: null, image_url: null, is_preset: false, is_published: false, owner_id: null } })}><Icon name="cart" size={15} /> В корзину</button>
                <Link to={`/configurator?config=${c.id}`} className="btn btn-sm">Открыть</Link>
                <button className="btn btn-sm btn-ghost" onClick={() => remove(c.id, c.name)}><Icon name="trash" size={15} /> Удалить</button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  )
}
