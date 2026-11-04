import type { OrderStatus } from '../api/types'

export const STATUS_LABEL: Record<OrderStatus, string> = {
  new: 'Новый',
  confirmed: 'Подтверждён',
  assembling: 'Собирается',
  shipped: 'Отправлен',
  completed: 'Выполнен',
  cancelled: 'Отменён',
}

export const STATUS_BADGE: Record<OrderStatus, string> = {
  new: 'badge-info',
  confirmed: 'badge-accent',
  assembling: 'badge-warning',
  shipped: 'badge-accent',
  completed: 'badge-success',
  cancelled: 'badge-danger',
}

/** Жизненный цикл заказа из backend/README.md. */
export const NEXT_STATUS: Record<OrderStatus, OrderStatus[]> = {
  new: ['confirmed', 'cancelled'],
  confirmed: ['assembling', 'cancelled'],
  assembling: ['shipped', 'cancelled'],
  shipped: ['completed'],
  completed: [],
  cancelled: [],
}

export const ALL_STATUSES = Object.keys(STATUS_LABEL) as OrderStatus[]
