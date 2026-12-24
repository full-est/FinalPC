```mermaid
flowchart TB
    UI["Браузер · React + TypeScript"] <-->|HTTP| N["Nginx · статика и прокси"]
    N <-->|"/api/v1 · JSON"| R
    subgraph API["FastAPI · одно приложение"]
        R["Роутеры и схемы Pydantic"]
        D["Depends · пользователь, роль, зависимости"] --> R
        R --> S["Сервисы · каталог, конфигуратор, корзина, заказы"]
        S --> P["Репозитории · запросы"]
        S --> U["Unit of Work · commit / rollback"]
        P --> A["Общая AsyncSession на запрос"]
        U --> A
    end
    A <-->|SQL| DB[("PostgreSQL 16")]
    M["Alembic · миграции при старте"] -.-> DB
```

## 2. База данных · 11 таблиц

```mermaid
erDiagram
    categories ||--o{ components : "категория"
    components ||--o| stock : "остаток"
    components ||--o{ build_components : "деталь"
    builds ||--o{ build_components : "состав"
    users o|--o{ builds : "владелец"
    users ||--o| carts : "корзина"
    carts ||--o{ cart_items : "позиции"
    components o|--o{ cart_items : "товар"
    builds o|--o{ cart_items : "ПК"
    users ||--o{ orders : "покупатель"
    orders ||--o{ order_items : "позиции"
    components o|--o{ order_items : "товар"
    builds o|--o{ order_items : "ПК"
    orders ||--o{ order_status_history : "история"
    users o|--o{ order_status_history : "автор изменения"
```


## 3. Покупатель · от гостевой корзины до отмены заказа

```mermaid
flowchart TB
    A["Гость выбирает «Старт 1080p»"] --> B["Корзина в браузере"]
    B --> C{"Есть сессия?"}
    C -->|Нет| D["Регистрация или вход"]
    D --> E["Перенос позиций на сервер"]
    C -->|Да| F["Серверная корзина"]
    E --> F
    F --> G["Контакты и адрес · POST /orders"]
    G --> H{"Остатков хватает после блокировки строк?"}
    H -->|Нет| I["Ошибка · заказ не создан"]
    H -->|Да| J["Списание, снимок заказа, очистка корзины"]
    J --> K["COMMIT · заказ new"]
    K --> L["Перезагрузка страницы и отмена"]
    L --> M["Возврат деталей · статус cancelled"]
    M --> N["Конфигуратор · проверка и сохранение ПК в кабинете"]
```


## 4. Администратор · доступ, склад и цена ПК

```mermaid
flowchart TB
    A["Открытие /admin"] --> B{"Есть сессия?"}
    B -->|Нет| C["Форма входа"]
    C --> D{"Роль admin?"}
    B -->|Да| D
    D -->|Нет| E["Нет доступа · API возвращает 403"]
    D -->|Да| F["Обзор · четыре показателя заказов"]
    F --> G["Поиск DEMO-10 · плата B550-PLUS"]
    G --> H["PATCH /admin/components/{id}"]
    H --> I["Себестоимость 9 100 ₽ · порог 7 шт."]
    I --> J["Проверка сохранённой категории motherboard"]
    J --> K["Редактирование ПК «Старт 1080p»"]
    K --> L["PATCH /admin/builds/{id}"]
    L --> M["Проверка итоговой цены 59 990 ₽"]
```

