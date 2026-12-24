import { http } from './client'
import type {
  AdminOrderFilters, Build, BuildInput, Category, Component, ComponentFilters, ComponentInput, ConfigCheck,
  Cart, ConfigItemInput, Configuration, Order, OrderCreate, OrderStatus, Page, TokenPair, User, UserRole,
} from './types'

export { ApiError } from './errors'

// Lists used as selectors need the full set, including entries after the first page.
export async function allPages<T>(load: (page: number) => Promise<Page<T>>) {
  const first = await load(1)
  const items = [...first.items]
  for (let page = 2; page <= first.pages; page++) items.push(...(await load(page)).items)
  return { ...first, items }
}

export const api = {
  categories: () => http.get<Category[]>('/categories'),
  components: (filters: ComponentFilters = {}) => http.get<Page<Component>>('/components', { ...filters }),
  component: (id: number) => http.get<Component>(`/components/${id}`),

  builds: (query: { sort?: 'price_asc' | 'price_desc'; page?: number; size?: number } = {}) =>
    http.get<Page<Build>>('/builds', { ...query }),
  build: (id: number) => http.get<Build>(`/builds/${id}`),

  saveConfiguration: (name: string, items: ConfigItemInput[]) => http.post<Build>('/configurator/configurations', { name, items }),
  checkConfiguration: (items: ConfigItemInput[]) => http.post<ConfigCheck>('/configurator/check', { items }),

  configurations: () => http.get<Configuration[]>('/configurator/configurations'),
  configuration: (id: number) => http.get<Configuration>(`/configurator/configurations/${id}`),
  deleteConfiguration: (id: number) => http.delete<void>(`/configurator/configurations/${id}`),

  // авторизация и личный кабинет
  register: async (data: { email: string; password: string; full_name?: string; phone?: string }) => {
    await http.post<unknown>('/auth/register', data)
    return http.post<TokenPair>('/auth/login', { email: data.email, password: data.password })
  },
  login: (email: string, password: string) => http.post<TokenPair>('/auth/login', { email, password }),
  refresh: (refresh_token: string) => http.post<TokenPair>('/auth/refresh', { refresh_token }),
  me: () => http.get<User>('/users/me'),
  updateMe: (data: { full_name?: string | null; phone?: string | null }) => http.patch<User>('/users/me', data),
  changePassword: (current_password: string, new_password: string) =>
    http.post<void>('/users/me/password', { current_password, new_password }),

  // серверная корзина (для авторизованных)
  cart: () => http.get<Cart>('/cart'),
  addCartItem: (item: { component_id?: number; build_id?: number; quantity: number }) => http.post<Cart>('/cart/items', item),
  setCartItem: (id: number, quantity: number) => http.patch<Cart>(`/cart/items/${id}`, { quantity }),
  removeCartItem: (id: number) => http.delete<Cart>(`/cart/items/${id}`),
  clearCart: () => http.delete<Cart | void>('/cart').then(cart => cart ?? { items: [], total_price: '0.00', total_quantity: 0 }),

  orders: (query: { page?: number; size?: number } = {}) => http.get<Page<Order>>('/orders', { ...query }),
  cancelOrder: (id: number) => http.post<Order>(`/orders/${id}/cancel`),
  createOrder: (data: OrderCreate) => http.post<Order>('/orders', data),
  order: (id: number) => http.get<Order>(`/orders/${id}`),

  admin: {
    summary: () => http.get<{ total: number; new: number; in_progress: number; revenue: string }>('/admin/orders/summary'),
    categories: () => http.get<Category[]>('/admin/categories'),
    createCategory: (data: { slug: string; name: string }) => http.post<Category>('/admin/categories', data),
    updateCategory: (id: number, data: Partial<{ slug: string; name: string }>) => http.patch<Category>(`/admin/categories/${id}`, data),
    deleteCategory: (id: number) => http.delete<void>(`/admin/categories/${id}`),

    components: (query: { category?: string; search?: string; is_active?: boolean; low_stock?: boolean; page?: number; size?: number } = {}) =>
      http.get<Page<Component>>('/admin/components', { ...query }),
    createComponent: (data: ComponentInput) => http.post<Component>('/admin/components', data),
    updateComponent: (id: number, data: Partial<ComponentInput>) => http.patch<Component>(`/admin/components/${id}`, data),
    deleteComponent: (id: number) => http.delete<void>(`/admin/components/${id}`),
    setStock: (id: number, quantity: number) => http.put<{ component_id: number; quantity: number }>(`/admin/components/${id}/stock`, { quantity }),
    adjustStock: (id: number, delta: number) => http.post<{ component_id: number; quantity: number }>(`/admin/components/${id}/stock/adjust`, { delta }),

    builds: (query: { page?: number; size?: number } = {}) => http.get<Page<Build>>('/admin/builds', { ...query }),
    build: (id: number) => http.get<Build>(`/admin/builds/${id}`),
    createBuild: (data: BuildInput) => http.post<Build>('/admin/builds', data),
    updateBuild: (id: number, data: Partial<BuildInput>) => http.patch<Build>(`/admin/builds/${id}`, data),
    deleteBuild: (id: number) => http.delete<void>(`/admin/builds/${id}`),

    users: (query: { search?: string; role?: UserRole; page?: number; size?: number } = {}) => http.get<Page<User>>('/admin/users', { ...query }),
    updateUser: (id: number, data: { role?: UserRole; is_active?: boolean }) => http.patch<User>(`/admin/users/${id}`, data),

    orders: (filters: AdminOrderFilters = {}) => http.get<Page<Order>>('/admin/orders', { ...filters }),
    order: (id: number) => http.get<Order>(`/admin/orders/${id}`),
    setOrderComment: (id: number, admin_comment: string) => http.patch<Order>(`/admin/orders/${id}`, { admin_comment }),
    setOrderStatus: (id: number, status: OrderStatus, comment?: string) =>
      http.patch<Order>(`/admin/orders/${id}/status`, { status, comment }),
  },
}
