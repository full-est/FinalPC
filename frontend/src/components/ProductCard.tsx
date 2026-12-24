import { Link } from 'react-router-dom'
import type { Component } from '../api/types'
import { formatPrice } from '../lib/format'
import { highlights } from '../lib/specs'
import { AddToCartButton } from './AddToCartButton'
import { ProductImage } from './ProductImage'

export function StockBadge({ qty, low }: { qty: number; low?: boolean }) {
  if (qty <= 0) return <span className="badge badge-danger">Нет в наличии</span>
  if (low ?? (qty <= 5)) return <span className="badge badge-warning">Осталось {qty} шт.</span>
  return <span className="badge badge-success">В наличии</span>
}

export function ProductCard({ item }: { item: Component }) {
  return (
    <article className="card card-hover pcard">
      <Link to={`/catalog/${item.id}`} className="pcard-link" aria-label={item.name}>
        <ProductImage src={item.image_url} category={item.category?.slug} label={item.name} />
      </Link>
      <div className="pcard-body">
        <div className="row-between">
          <span className="pcard-brand">{item.brand}</span>
          <StockBadge qty={item.stock_quantity} low={item.is_low_stock} />
        </div>
        <Link to={`/catalog/${item.id}`} className="pcard-title">{item.name}</Link>
        <ul className="pcard-specs">
          {highlights(item).map(h => <li key={h}>{h}</li>)}
        </ul>
      </div>
      <div className="pcard-foot">
        <strong className="pcard-price mono">{formatPrice(item.price)}</strong>
        <AddToCartButton type="component" item={item} />
      </div>
    </article>
  )
}
