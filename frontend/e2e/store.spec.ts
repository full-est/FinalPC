import { test, expect } from '@playwright/test'
import { randomUUID } from 'node:crypto'

test('guest cart, registration, checkout, cancellation and configuration', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('response', r => {
    if (r.url().includes('/api/') && r.status() >= 400) errors.push(r.status() + ' ' + r.url())
  })
  await page.goto('/')
  await expect(page.locator('.bcard-title')).toHaveCount(3)
  await page.goto('/catalog')
  await expect(page.locator('.pcard-title')).toHaveCount(12)
  await page.goto('/builds')
  await page.locator('.bcard-title', { hasText: 'Старт 1080p' }).click()
  const buildId = page.url().split('/').pop()
  await page.getByRole('button', { name: /Добавить в корзину:/ }).click()
  await page.goto('/cart')
  await page.getByRole('link', { name: 'Оформить заказ' }).click()
  await page.getByRole('link', { name: 'Зарегистрироваться' }).click()
  const password = randomUUID()
  await page.fill('#email', randomUUID() + '@example.com')
  await page.fill('#password', password)
  await page.fill('#password2', password)
  await page.getByRole('button', { name: 'Создать аккаунт' }).click()
  await page.fill('#name', 'Тестовый покупатель')
  await page.fill('#phone', '+79001234567')
  await page.fill('#address', 'Тестовый адрес')
  await expect(page.getByText('Старт 1080p', { exact: false }).first()).toBeVisible()
  await page.click('button[type=submit]')
  await expect(page.locator('.success-banner')).toBeVisible()
  await page.reload()
  page.once('dialog', dialog => dialog.accept())
  const cancelled = page.waitForResponse(r => r.url().endsWith('/cancel'))
  await page.getByRole('button', { name: 'Отменить заказ' }).click()
  expect((await (await cancelled).json()).status).toBe('cancelled')
  await page.goto('/configurator?build=' + buildId)
  await page.getByRole('button', { name: 'Сохранить в кабинете' }).click()
  await page.fill('#cfg-name', 'Тестовая сборка')
  await page.getByRole('button', { name: 'Сохранить', exact: true }).click()
  await expect(page.getByText('Сборка сохранена в личном кабинете')).toBeVisible()
  await page.goto('/account/configurations')
  await expect(page.getByText('Тестовая сборка')).toBeVisible()
  expect(errors).toEqual([])
})

test('catalog filters and access boundaries', async ({ request }) => {
  const result = await request.get('/api/v1/components?category=cpu&brand=AMD,Intel&size=100')
  const products = (await result.json()).items
  expect(new Set(products.map((p: { brand: string }) => p.brand))).toEqual(new Set(['AMD', 'Intel']))
  expect(products[0]).not.toHaveProperty('cost_price')
  expect((await request.get('/api/v1/admin/orders/summary')).status()).toBe(401)
  const builds = (await (await request.get('/api/v1/builds')).json()).items
  expect(builds.length).toBe(6)
  for (const build of builds) {
    const response = await request.post('/api/v1/configurator/check', {
      data: { items: build.items.map((item: { component: { id: number }; quantity: number }) => ({
        component_id: item.component.id, quantity: item.quantity,
      })) },
    })
    expect(await response.json(), build.name).toMatchObject({ compatible: true, complete: true })
  }
})

test('admin summary, SKU search and price editing', async ({ page }) => {
  test.skip(!process.env.E2E_ADMIN_PASSWORD, 'Requires a disposable admin on the test database')
  await page.goto('/admin')
  await page.fill('#email', 'e2e-admin@example.com')
  await page.fill('#password', process.env.E2E_ADMIN_PASSWORD!)
  await page.getByRole('button', { name: 'Войти' }).click()
  await expect(page.locator('.stat-value')).toHaveCount(4)
  await page.goto('/admin/components')
  await page.getByPlaceholder('Название, бренд или артикул').fill('DEMO-10')
  const row = page.locator('tbody tr').filter({ hasText: 'B550-PLUS' })
  await row.getByRole('button', { name: 'Редактировать' }).click()
  await page.fill('#c-cost', '9100')
  await page.fill('#c-low', '7')
  const saved = page.waitForResponse(r => r.request().method() === 'PATCH')
  await page.click('button[type=submit]')
  expect(await (await saved).json()).toMatchObject({
    cost_price: '9100.00', low_stock_threshold: 7, category: { slug: 'motherboard' },
  })
  await page.goto('/admin/builds')
  await page.locator('tbody tr').filter({ hasText: 'Старт 1080p' }).getByRole('button', { name: 'Редактировать' }).click()
  await page.fill('#b-price', '59990')
  const preset = page.waitForResponse(r => r.request().method() === 'PATCH')
  await page.click('button[type=submit]')
  expect(await (await preset).json()).toMatchObject({ price: '59990.00' })
})
