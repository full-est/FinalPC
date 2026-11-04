import { Link } from 'react-router-dom'
import { Icon } from '../components/Icon'
import { ProductImage } from '../components/ProductImage'
import { EmptyState, PageHead, Spinner } from '../components/ui'
import { useCart } from '../hooks/useCart'
import { formatPrice } from '../lib/format'
import { sortedItems } from '../lib/build'
import '../styles/catalog.css'
import '../styles/builds.css'
import '../styles/cart.css'

export default function Cart() {
  const { rows, total, count, loading, setQuantity, remove, clear } = useCart()

  if (loading && rows.length === 0) return <div className="container page"><Spinner /></div>

  if (rows.length === 0) {
    return (
      <div className="container page">
        <PageHead crumbs={[{ to: '/', label: 'Главная' }, { label: 'Корзина' }]} title="Корзина" />
        <EmptyState icon="cart" title="В корзине пока пусто" text="Выберите готовую сборку или соберите свой компьютер в конфигураторе."
          action={<div className="row"><Link to="/builds" className="btn btn-primary">Готовые ПК</Link><Link to="/configurator" className="btn">Конфигуратор</Link></div>} />
      </div>
    )
  }

  const hasProblem = rows.some(r => r.max < r.quantity)

  return (
    <div className="container page">
      <PageHead
        crumbs={[{ to: '/', label: 'Главная' }, { label: 'Корзина' }]}
        title="Корзина"
        actions={<button className="btn btn-ghost" onClick={clear}><Icon name="trash" size={16} /> Очистить</button>}
      />

      <div className="build-layout">
        <ul className="stack">
          {rows.map(r => {
            const category = r.type === 'build' ? 'build' : r.component?.category?.slug
            const link = r.type === 'build' ? `/builds/${r.build!.id}` : `/catalog/${r.component!.id}`
            const short = r.max < r.quantity
            return (
              <li key={r.key} className="card cart-line">
                <div className="cart-line-main">
                  <ProductImage category={category} size="sm" label={r.title} />
                  <div className="grow">
                    <Link to={link} className="part-name">{r.title}</Link>
                    <div className="muted cart-meta">
                      {r.type === 'build' ? (r.build!.is_preset ? 'Готовая сборка' : 'Ваша конфигурация') : r.component!.brand}
                      {' · '}{formatPrice(r.unitPrice)} за шт.
                    </div>
                    {short && <div className="field-error">{r.max > 0 ? `Доступно только ${r.max} шт.` : 'Нет в наличии'}</div>}
                  </div>

                  <div className="qty" role="group" aria-label="Количество">
                    <button className="btn btn-icon btn-sm" aria-label="Меньше" disabled={r.quantity <= 1} onClick={() => setQuantity(r.key, r.quantity - 1)}><Icon name="minus" size={14} /></button>
                    <span className="mono qty-value">{r.quantity}</span>
                    <button className="btn btn-icon btn-sm" aria-label="Больше" disabled={r.quantity >= r.max} onClick={() => setQuantity(r.key, r.quantity + 1)}><Icon name="plus" size={14} /></button>
                  </div>
                  <strong className="mono cart-total">{formatPrice(r.lineTotal)}</strong>
                  <button className="btn btn-ghost btn-icon" aria-label={`Удалить ${r.title}`} onClick={() => remove(r.key)}><Icon name="x" size={18} /></button>
                </div>

                {r.type === 'build' && (
                  <details className="cart-details">
                    <summary>Состав сборки</summary>
                    <ul>
                      {sortedItems(r.build!).map(i => (
                        <li key={i.component.id}><span>{i.component.name}</span><span className="mono muted">{formatPrice(i.component.price)}</span></li>
                      ))}
                      <li><span>Сборка и тестирование</span><span className="mono muted">{formatPrice(r.unitPrice - r.build!.items.reduce((s, i) => s + Number(i.component.price) * i.quantity, 0))}</span></li>
                    </ul>
                  </details>
                )}
              </li>
            )
          })}
        </ul>

        <aside className="card summary">
          <h3>Ваш заказ</h3>
          <dl className="price-lines">
            <div><dt>Товаров</dt><dd className="mono">{count}</dd></div>
            <div><dt>Доставка</dt><dd>рассчитает менеджер</dd></div>
          </dl>
          <div className="row-between total-line">
            <span>Итого</span>
            <strong className="product-price mono">{formatPrice(total)}</strong>
          </div>
          {hasProblem
            ? <button className="btn btn-primary btn-lg btn-block" disabled>Исправьте количество</button>
            : <Link to="/checkout" className="btn btn-primary btn-lg btn-block">Оформить заказ <Icon name="arrowRight" size={18} /></Link>}
          <Link to="/catalog" className="btn btn-ghost btn-block">Продолжить покупки</Link>
        </aside>
      </div>
    </div>
  )
}
