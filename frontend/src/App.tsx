import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import { ToastProvider } from './components/Toast'
import { CartProvider } from './hooks/useCart'
import AdminBuilds from './pages/admin/AdminBuilds'
import AdminCategories from './pages/admin/AdminCategories'
import AdminComponents from './pages/admin/AdminComponents'
import AdminDashboard from './pages/admin/AdminDashboard'
import AdminLayout from './pages/admin/AdminLayout'
import AdminOrder from './pages/admin/AdminOrder'
import AdminOrders from './pages/admin/AdminOrders'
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
            <Route path="checkout" element={<Checkout />} />
            <Route path="orders/:id" element={<OrderPage />} />
            <Route path="admin" element={<AdminLayout />}>
              <Route index element={<AdminDashboard />} />
              <Route path="orders" element={<AdminOrders />} />
              <Route path="orders/:id" element={<AdminOrder />} />
              <Route path="components" element={<AdminComponents />} />
              <Route path="builds" element={<AdminBuilds />} />
              <Route path="categories" element={<AdminCategories />} />
            </Route>
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </BrowserRouter>
      </CartProvider>
    </ToastProvider>
  )
}
