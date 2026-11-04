import { ApiError } from '../../api/errors'
import type { ConfigItemInput } from '../../api/types'
import { checkConfiguration } from '../compatibility'
import { db, findComponent, nextId, save, serializeBuild } from '../db'
import { route } from '../router'

export function resolveItems(items: ConfigItemInput[] | undefined) {
  return (items ?? []).map(i => {
    const component = findComponent(i.component_id)
    if (!component) throw new ApiError(404, `Комплектующая #${i.component_id} не найдена`, 'not_found')
    return { component, quantity: Math.max(1, i.quantity || 1) }
  })
}

route('POST', '/configurator/check', ({ body }) => checkConfiguration(resolveItems(body?.items)))

route('POST', '/configurator/configurations', ({ body }) => {
  const items = resolveItems(body?.items)
  const check = checkConfiguration(items)
  if (!check.complete) throw new ApiError(400, 'Сохранить можно только полную конфигурацию', 'business_rule_violation')
  if (!check.compatible) throw new ApiError(400, 'В конфигурации есть несовместимые комплектующие', 'business_rule_violation', check.issues)

  const rec = {
    id: nextId('build'),
    name: String(body?.name || 'Своя сборка'),
    slug: null, description: null, image_url: null,
    is_preset: false, is_published: false, owner_id: null,
    created_at: new Date().toISOString(),
    items: items.map(i => ({ component_id: i.component.id, quantity: i.quantity })),
  }
  db.builds.push(rec)
  save()
  return serializeBuild(rec)
})
