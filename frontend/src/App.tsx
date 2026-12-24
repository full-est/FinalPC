import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import { RequireAuth } from './components/RequireAuth'
import { ToastProvider } from './components/Toast'
import { AuthProvider } from './hooks/useAuth'
import { CartProvider } from './hooks/useCart'
import AccountConfigs from './pages/account/AccountConfigs'
import AccountLayout from './pages/account/AccountLayout'
import AccountOrders from './pages/account/AccountOrders'
import Profile from './pages/account/Profile'
import AdminBuilds from './pages/admin/AdminBuilds'
import AdminCategories from './pages/admin/AdminCategories'
import AdminComponents from './pages/admin/AdminComponents'
import AdminDashboard from './pages/admin/AdminDashboard'
import AdminLayout from './pages/admin/AdminLayout'
import AdminOrder from './pages/admin/AdminOrder'
import AdminOrders from './pages/admin/AdminOrders'
import AdminUsers from './pages/admin/AdminUsers'
import AuthPage from './pages/AuthPage'
import BuildPage from './pages/BuildPage'
import Builds from './pages/Builds'
import Cart from './pages/Cart'
import Catalog from './pages/Catalog'
import Checkout from './pages/Checkout'
import Configurator from './pages/Configurator'
import Home from './pages/Home'
import NotFound from './pages/NotFound'
import OrderPage from './pages/OrderPage'
import Product from './pages/Product'

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
      <CartProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="catalog" element={<Catalog />} />
            <Route path="catalog/:id" element={<Product />} />
            <Route path="builds" element={<Builds />} />
            <Route path="builds/:id" element={<BuildPage />} />
            <Route path="configurator" element={<Configurator />} />
            <Route path="cart" element={<Cart />} />
            <Route path="checkout" element={<RequireAuth><Checkout /></RequireAuth>} />
            <Route path="orders/:id" element={<RequireAuth><OrderPage /></RequireAuth>} />
            <Route path="login" element={<AuthPage mode="login" />} />
            <Route path="register" element={<AuthPage mode="register" />} />
            <Route path="account" element={<RequireAuth><AccountLayout /></RequireAuth>}>
              <Route index element={<Profile />} />
              <Route path="orders" element={<AccountOrders />} />
              <Route path="configurations" element={<AccountConfigs />} />
            </Route>
            <Route path="admin" element={<RequireAuth admin><AdminLayout /></RequireAuth>}>
              <Route index element={<AdminDashboard />} />
              <Route path="orders" element={<AdminOrders />} />
              <Route path="orders/:id" element={<AdminOrder />} />
              <Route path="components" element={<AdminComponents />} />
              <Route path="builds" element={<AdminBuilds />} />
              <Route path="categories" element={<AdminCategories />} />
              <Route path="users" element={<AdminUsers />} />
            </Route>
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </BrowserRouter>
      </CartProvider>
      </AuthProvider>
    </ToastProvider>
  )
}
