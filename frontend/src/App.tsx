import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import { ToastProvider } from './components/Toast'
import { CartProvider } from './hooks/useCart'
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
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </BrowserRouter>
      </CartProvider>
    </ToastProvider>
  )
}
