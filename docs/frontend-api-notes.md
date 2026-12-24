# Архив предположений до подключения API

Текущий запуск описан в [README](../README.md). Ниже сохранены исходные ожидания моков.

Бэкенд в репозитории опубликован частично (модели, настройки, обработка ошибок), поэтому фронтенд писался по контракту из `backend/README.md` и по ORM-моделям. Всё, что в контракте не описано, фронтенд предполагает так, как записано ниже. Если реальные схемы отличаются — правятся только `frontend/src/api/types.ts` и `frontend/src/api/index.ts`.

## Предположения о схемах

| Что | Как предполагает фронтенд |
|---|---|
| Списки | `{ items, total, page, size, pages }`, параметры `page`, `size` |
| Цены | строка Decimal (`"17990.00"`) |
| Комплектующая | поля модели `Component` + `category {id, slug, name}` + `stock_quantity` |
| Сборка | поля `Build` + `items: [{component, quantity}]` + `price` (сумма комплектующих + `BUILD_ASSEMBLY_FEE`) |
| Фильтры `GET /components` | `category` (slug), `brand`, `search`, `min_price`, `max_price`, `in_stock`, `sort` (`price_asc`, `price_desc`, `name`, `newest`) |
| `POST /configurator/check` | тело `{items: [{component_id, quantity}]}`, ответ `{compatible, complete, components_price, assembly_fee, total_price, power_draw, issues: [{severity, message, category}]}` |
| Конфигурации | `POST/GET /configurator/configurations`, `GET/DELETE …/{id}` |
| Корзина | `GET/DELETE /cart`, `POST /cart/items {component_id|build_id, quantity}`, `PATCH /cart/items/{id} {quantity}` — все возвращают актуальную корзину `{items, total_price, total_quantity}` |
| Регистрация | `POST /auth/register` может вернуть что угодно (2xx), фронтенд после неё сам вызывает `/auth/login` |
| Токены | `{access_token, refresh_token}`; при 401 фронтенд один раз вызывает `POST /auth/refresh {refresh_token}` |
| Админка | пути и поля из таблицы «Админка» в `backend/README.md`; для заказов также `search` и `date_from/date_to` |
| Статистика | отдельного эндпоинта нет — «Обзор» админки считает по `GET /admin/orders?size=100` (нужен `size` до 100) |

## Открытые вопросы к бэкенду

1. **Заказ гостем.** По контракту `POST /orders` собирает заказ из серверной корзины — то есть нужна авторизация. Для прототипа фронтенд позволяет оформить заказ без входа (в `POST /orders` передаётся поле `items`), а свою конфигурацию — сохранить без входа. Нужно либо поддержать это на бэкенде, либо оставить только авторизованный сценарий — тогда гостю достаточно показывать окно входа (в конфигураторе обработка 401 уже есть).
2. **Список брендов для фильтра.** Сейчас берётся из `GET /components?category=…&size=100`. Лучше отдельный эндпоинт с фасетами (бренды, мин/макс цена).
3. **Ключи `specs`** в мок-данных: `socket`, `memory_type`, `form_factor`, `form_factors`, `ram_slots`, `max_ram_gb`, `tdp`, `wattage`, `length_mm`, `max_gpu_length_mm`, `sockets`, `capacity_gb`, `speed_mhz`, `modules`, … Они должны совпадать с `api/configurator/compatibility.py`.
4. **Изображения.** У товаров и сборок нет фото — фронтенд рисует заглушку по категории. Если `image_url` заполнен, показывается он.
5. **Пользователи в `status_history`.** Админке нужно имя автора смены статуса (сейчас показывается только `changed_by_id`).
