import type { Category, Specs } from '../api/types'
import catalog from './catalog.json'

export const CATEGORIES: Category[] = catalog.CATEGORIES
export const COMPONENTS = catalog.COMPONENTS as unknown as Array<{
  id: number
  category: string
  brand: string
  name: string
  price: number
  stock: number
  specs: Specs
  description: string
}>
export const BUILDS = catalog.BUILDS
