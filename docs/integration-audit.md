# Сверка фронтенда с FastAPI

Срез на коммите `a243b44`. Это дополнение к [исходным предположениям фронтенда](frontend-api-notes.md). Префикс всех путей — `/api/v1`. Приоритет P0 означает поломку основного сценария или риск порчи данных, P1 — неверное поведение отдельных функций, P2 — расхождение типов без явного сбоя текущего экрана.

## Как проверялось

Сопоставлены [вызовы](../frontend/src/api/index.ts), [типы](../frontend/src/api/types.ts), страницы, хуки, моки и OpenAPI из [приложения](../backend/src/main.py). У клиента 47 мест вызова, 46 уникальных пар метода и пути, все 46 есть среди 50 операций FastAPI. Повторяется вход после регистрации. Клиент не объявляет GET /health, PUT /configurator/configurations/{id}, GET /admin/components/{id}, GET /admin/users/{id}. Обёртка GET /admin/builds/{id} есть, форма редактирует объект из списка.

В FastAPI TestClient с тестовыми зависимостями регистрация дала 201, вход, refresh и профиль — 200. Гостевые POST /orders и POST /configurator/configurations дали 401. С подменой сервисов списков и реальным разбором параметров оба GET /components?category=cpu&page=2&size=12 и GET /builds?sort=price_asc&size=3 передали сервису limit=20, offset=0. Данные в ответе на эти две пробы синтетические. Браузер и PostgreSQL в этой проверке не запускались.

## Матрица вызовов

Общее для всех семи постраничных списков — клиент посылает page и size, ожидает items, total, page, size, pages. Сервер принимает и возвращает limit и offset вместе с items и total. По умолчанию limit=20, максимум 100. Для клиента нужны limit=size, offset=(page−1)×size, pages=ceil(total/size). Сохранённые конфигурации и категории возвращаются массивами.

| Экран или действие | Запрос | Что произойдёт с реальным API |
|---|---|---|
| Главная, каталог, мастер | GET /categories | Совпадает. Для шагов и правил важны стабильные slug категорий. |
| Catalog, Configurator | GET /components | P0. category, brand, search, min_price, max_price, in_stock и sort совпадают. В ComponentShort нет specs, а highlights читает их без проверки. Размеры 12 и 100 игнорируются. Бренды вычисляются по одной странице. |
| Product, восстановление гостевой корзины, добавление из карточки | GET /components/{id} | Детальная схема содержит specs и sku. P2. Вместо category_id есть category.id, нет is_active. Для корпуса нужен массив form_factors. |
| Home, Builds | GET /builds | P0. Запрашиваются 3 или 9 сборок. Нет сортировки по цене. BuildShort не содержит состава, buildSummary и inStock обращаются к items. |
| BuildPage, копирование сборки, гостевая корзина | GET /builds/{id} | P0. Состав называется components, вложенный ComponentShort без specs. Цена во всех Build — объект с components_price, assembly_fee, total_price. Клиент ожидает строку, Number(price) даст NaN. |
| Выбор или удаление детали при непустом выборе, задержка 150 мс | POST /configurator/check | P0. items с component_id и quantity подходят. Клиент читает complete, compatible, три суммы и power_draw. Сервер отдаёт is_complete, is_compatible, price с тремя суммами, missing_categories, без мощности. issues содержат code и component_ids вместо необязательной category. Кнопки остаются выключенными. |
| Сохранение в кабинете или первый шаг добавления своей сборки в корзину | POST /configurator/configurations | name и items подходят. Нужен вход и полная совместимая сборка. Мок разрешает гостя. Ответ BuildRead требует преобразования. Повторное сохранение перед добавлением создаёт новую запись. |
| AccountConfigs, открытие в мастере | GET /configurator/configurations и GET /configurator/configurations/{id} | P0. Список BuildShort без created_at и состава, детальная BuildRead без created_at. При загрузке мастер теряет quantity и оставляет один товар на категорию. |
| Удаление из кабинета | DELETE /configurator/configurations/{id} | Успех без тела подходит. |
| Регистрация и вход | POST /auth/register, POST /auth/login | JSON подходит. После регистрации клиент отдельно входит. Пароль от 8 символов, максимум 72 байта. |
| Восстановление сессии, 401 за пределами /auth | POST /auth/refresh, GET /users/me | Bearer и TokenPair подходят. Один повтор исходного запроса. P2. В UserRead нет is_active. |
| Профиль | PATCH /users/me, POST /users/me/password | full_name и phone допускают null, current_password и new_password соответствуют. Проверять ограничения телефона и пароля при 422. |
| После входа, добавление, изменение количества, удаление позиции | GET /cart, POST /cart/items, PATCH и DELETE /cart/items/{id} | P0 для сборок. Тела подходят, ровно один из component_id и build_id, количество 1–99. Клиент пересчитывает цену и предел количества по вложенному BuildShort без items, игнорирует unit_price, line_total и is_available. При входе неудачные переносы тоже удаляются из локальной корзины. |
| Очистка и завершение заказа | DELETE /cart | P2. Сервер возвращает 204, тип клиента обещает Cart. Обращение server?.items переживёт пустой ответ. После заказа сервер уже очистил корзину, повторный DELETE может удалить новые позиции другой вкладки. |
| Checkout | POST /orders | P0 для гостя. Вход обязателен. У вошедшего контактные поля подходят, заказ собирается из серверной корзины. Поле items не входит в OrderCreate. |
| История, карточка, отмена | GET /orders, GET /orders/{id}, POST /orders/{id}/cancel | P1. Список просит 8. Суммы, состав и статусы совпадают. В OrderRead нет user_id, проверка shown.user_id === user.id скрывает отмену для new и confirmed. История для покупателя без id, comment и автора. admin_comment показывается покупателю как сообщение магазина. |
| AdminCategories | GET и POST /admin/categories, PATCH и DELETE /admin/categories/{id} | Формат подходит. Смена slug способна отключить правила совместимости. |
| AdminComponents, AdminBuilds, обзор | GET и POST /admin/components, PATCH и DELETE /admin/components/{id} | P0. В ответе нет category_id. Форма подставляет первую категорию и отправляет её при сохранении. Создание со stock_quantity поддержано. P1. low_stock игнорируется, мок выбирает остатки до 5 включительно. |
| Установка и коррекция остатков | PUT /admin/components/{id}/stock, POST /admin/components/{id}/stock/adjust | quantity и delta подходят. P2. Возвращается StockRead с component_id и quantity. Экран перечитывает список, ответ не использует. |
| AdminBuilds | GET и POST /admin/builds, GET, PATCH и DELETE /admin/builds/{id} | P0. Форма отправляет items правильно, список читает b.items.length вместо components.length. Цена вложенная. При пересохранении количество каждой детали станет 1. |
| AdminUsers | GET /admin/users, PATCH /admin/users/{id} | search, role, is_active и ответ подходят. Список просит 15. |
| AdminOrders, обзор | GET /admin/orders | P1. status поддержан. search игнорируется. В типах date_from/date_to, сервер принимает created_from/created_to, экран сейчас даты не отправляет. Обзор вычисляет выручку и счётчики по первой странице, даже 100 заказов недостаточно для общей статистики. |
| AdminOrder | GET и PATCH /admin/orders/{id}, PATCH /admin/orders/{id}/status | admin_comment, status, comment подходят. История содержит объект changed_by вместо changed_by_id. Сервер отдаёт allowed_statuses, UI дублирует переходы локально. |

## Что согласовать до наполнения БД

- [Мок](../frontend/src/mock/compatibility.ts) требует 8 категорий. [Сервер](../backend/src/api/configurator/compatibility.py) требует 6, GPU и кулер необязательны. Мок проверяет остаток в совместимости и требует запас мощности, сервер различает недостаток мощности и предупреждение о запасе. Наличие и техническую совместимость стоит показывать отдельно.
- Пары ключей мок → сервер для платы, корпуса и кулера — ram_slots → memory_slots, form_factors → supported_form_factors, tdp → max_tdp. Для CPU и GPU tdp остаётся tdp. Без ключей сервер пропускает проверки. Валидировать типы характеристик при записи, протестировать неполные данные. Сборочный сбор по умолчанию совпадает, 2000 ₽.
- [Мапперы сборок](../backend/src/api/builds/mappers.py) уже получают загруженные позиции. Добавить в ответы данные для карточек без дополнительных запросов на каждую сборку. Не раскрывать владельца чужой сборки и служебную историю заказов. Для отмены лучше вернуть can_cancel.
- [Клиент](../frontend/src/api/client.ts) выбирает мок только при VITE_USE_MOCK=true. В образце true, локального frontend/.env при проверке нет. Vite проксирует /api на localhost:8000. Для развёрнутой сборки нужен прокси или VITE_API_URL с префиксом и настроенный CORS. Проверить на чистом профиле браузера, поскольку pcstore.auth, pcstore.cart и pcstore.configurator не разделены по режимам.

## Приёмка на отдельной тестовой БД

1. Применить миграции, создать администратора, категории, минимум 21 товар, доступную и недоступную сборки. Проверить две страницы и сортировку до пагинации.
2. Открыть главную, каталог, карточки и мастер без ошибок рендера. Проверить пустые specs, несовместимый сокет, недостаточный БП, неполную и валидную сборки.
3. Перенести гостевую корзину после входа, включая недоступный товар. Проверить сохранение черновика, refresh токена и повторное открытие сборки.
4. Оформить заказ с товаром и сборкой. Сравнить цены, состав, остатки и пустую корзину. Отменить, проверить однократное восстановление остатков, историю и отказ другому пользователю.
5. Изменить цену товара из второй категории без смены категории, проверить остатки 5 и 6, поиск заказа, смену статуса, публичный комментарий и приватность служебных записей.
