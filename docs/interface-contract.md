# Проверка конфигурации · FR-3 / US-3

[Сценарий](01-requirements.md) · [Маршрут](../backend/src/api/configurator/router.py) · [Схемы](../backend/src/api/configurator/schemas.py) · [Расчёт](../backend/src/api/configurator/service.py)

Клиент магазина проверяет выбранные позиции перед сохранением. Гость может вызвать операцию без токена. Запрос не создаёт сборку и не резервирует товар.

`POST http://127.0.0.1:8000/api/v1/configurator/check` с Content-Type: application/json. В [Swagger UI](http://127.0.0.1:8000/docs) выберите check_configuration и вставьте тело из примера.

| Поле | Тип | Правило |
|---|---|---|
| items | массив объектов | Обязателен, от 1 до 30 позиций |
| items[].component_id | целое | Обязателен, ID активной детали из GET /api/v1/components. Повторять ID нельзя |
| items[].quantity | целое | От 1 до 8 включительно, по умолчанию 1 |

HTTP 200 возвращает JSON. В items лежат карточки component и количество quantity в порядке запроса. compatible — нет блокирующих конфликтов, complete — все обязательные категории присутствуют. Оба поля логические. missing_categories содержит коды недостающих категорий. issues перечисляет замечания с полями code, severity, message, category и component_ids. components_price и total_price — десятичные строки в рублях. power_draw — целая оценка мощности в ваттах.

## Успешный расчёт

Примеры воспроизводятся на новой демобазе. Один процессор допустим для промежуточного расчёта.

```json
{"items":[{"component_id":1}]}
```

Ответ 200

```json
{
  "items": [
    {
      "component": {
        "id": 1,
        "name": "Ryzen 5 5600",
        "brand": "AMD",
        "price": "9990.00",
        "image_url": null,
        "category": {
          "id": 1,
          "is_required": true,
          "max_quantity": 1,
          "sort_order": 1,
          "slug": "cpu",
          "name": "Процессоры"
        },
        "stock_quantity": 24,
        "category_id": 1,
        "specs": {
          "tdp": 65,
          "cores": 6,
          "socket": "AM4",
          "threads": 12,
          "base_ghz": 3.5,
          "boost_ghz": 4.4
        },
        "is_low_stock": false,
        "is_active": true
      },
      "quantity": 1
    }
  ],
  "issues": [],
  "missing_categories": [
    "case",
    "motherboard",
    "psu",
    "ram",
    "storage"
  ],
  "compatible": true,
  "complete": false,
  "components_price": "9990.00",
  "total_price": "9990.00",
  "power_draw": 165
}
```

## Отсутствующая или неактивная деталь

```json
{"items":[{"component_id":999999}]}
```

Ответ 404

```json
{
  "detail": "Комплектующая не найдена",
  "code": "component_not_found",
  "details": {
    "component_ids": [
      999999
    ]
  }
}
```

Клиент может подсветить позиции по details.component_ids и предложить обновить каталог. Расчёт не возвращается. Ошибки структуры запроса, включая дубликаты ID, дают 422.
