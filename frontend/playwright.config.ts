import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  timeout: 45000,
  use: {
    baseURL: process.env.STORE_URL || 'http://127.0.0.1:5173',
    channel: process.env.BROWSER_CHANNEL,
  },
})
