import { http } from './client'
import type {
  AdminOrderFilters, Build, BuildInput, Category, Component, ComponentFilters, ComponentInput, ConfigCheck,
  ConfigItemInput, Order, OrderCreate, OrderStatus, Page,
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

  admin: {
    categories: () => http.get<Category[]>('/admin/categories'),
    createCategory: (data: { slug: string; name: string }) => http.post<Category>('/admin/categories', data),
    updateCategory: (id: number, data: Partial<{ slug: string; name: string }>) => http.patch<Category>(`/admin/categories/${id}`, data),
    deleteCategory: (id: number) => http.delete<void>(`/admin/categories/${id}`),

    components: (query: { category?: string; search?: string; is_active?: boolean; low_stock?: boolean; page?: number; size?: number } = {}) =>
      http.get<Page<Component>>('/admin/components', { ...query }),
    createComponent: (data: ComponentInput) => http.post<Component>('/admin/components', data),
    updateComponent: (id: number, data: Partial<ComponentInput>) => http.patch<Component>(`/admin/components/${id}`, data),
    deleteComponent: (id: number) => http.delete<void>(`/admin/components/${id}`),
    setStock: (id: number, quantity: number) => http.put<Component>(`/admin/components/${id}/stock`, { quantity }),
    adjustStock: (id: number, delta: number) => http.post<Component>(`/admin/components/${id}/stock/adjust`, { delta }),

    builds: (query: { page?: number; size?: number } = {}) => http.get<Page<Build>>('/admin/builds', { ...query }),
    build: (id: number) => http.get<Build>(`/admin/builds/${id}`),
    createBuild: (data: BuildInput) => http.post<Build>('/admin/builds', data),
    updateBuild: (id: number, data: Partial<BuildInput>) => http.patch<Build>(`/admin/builds/${id}`, data),
    deleteBuild: (id: number) => http.delete<void>(`/admin/builds/${id}`),

    orders: (filters: AdminOrderFilters = {}) => http.get<Page<Order>>('/admin/orders', { ...filters }),
    order: (id: number) => http.get<Order>(`/admin/orders/${id}`),
    setOrderComment: (id: number, admin_comment: string) => http.patch<Order>(`/admin/orders/${id}`, { admin_comment }),
    setOrderStatus: (id: number, status: OrderStatus, comment?: string) =>
      http.patch<Order>(`/admin/orders/${id}/status`, { status, comment }),
  },
}
