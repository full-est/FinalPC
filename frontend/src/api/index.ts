import { http } from './client'
import type {
  Build, Category, Component, ComponentFilters, ConfigCheck, ConfigItemInput, Order, OrderCreate, Page,
} from './types'

export { ApiError } from './errors'

export const api = {
  categories: () => http.get<Category[]>('/categories'),
  components: (filters: ComponentFilters = {}) => http.get<Page<Component>>('/components', { ...filters }),
  component: (id: number) => http.get<Component>(`/components/${id}`),

  builds: (query: { sort?: 'price_asc' | 'price_desc'; page?: number; size?: number } = {}) =>
    http.get<Page<Build>>('/builds', { ...query }),
  build: (id: number) => http.get<Build>(`/builds/${id}`),

  saveConfiguration: (name: string, items: ConfigItemInput[]) => http.post<Build>('/configurator/configurations', { name, items }),
  checkConfiguration: (items: ConfigItemInput[]) => http.post<ConfigCheck>('/configurator/check', { items }),

  createOrder: (data: OrderCreate) => http.post<Order>('/orders', data),
  order: (id: number) => http.get<Order>(`/orders/${id}`),
}
