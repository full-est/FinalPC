# Проверка реализации

## CR-1. Цена выбранных позиций

Проверяемая версия [8520c05](https://github.com/full-est/FinalPC/commit/8520c05). [Контракт FR-3](interface-contract.md) допускает расчёт до заполнения обязательных категорий. [Путь через сервис](03-architecture.md) показывает, почему в итог попадают только фактические позиции.

На входе теста T-1 одна активная деталь за 9990 рублей и шесть обязательных категорий. Запросить проверку этой детали без quantity. Ожидается HTTP 200, одна штука, пять пропущенных категорий, compatible=true, complete=false, обе суммы "9990.00".

Из backend после установки зависимостей выполнить

```bash
python -m pytest -q -p no:cacheprovider tests/src/api/configurator/test_contract.py
```

01.01.2027 получено 6 passed. [T-1](../backend/tests/src/api/configurator/test_contract.py) подтвердил указанные поля и мощность 165 Вт. T-2 проверил неизвестный ID, T-3 — четыре недопустимых состава. Подменены репозитории каталога, запрос проходит через ASGI и реальные правила сервиса. Текущее требование выполняется. Критерии будущей оценки приведены отдельно в [CR-1](02-validation.md).

## Приёмка API · 01.01.2027

[Критерии](01-requirements.md) · [Подготовка стенда](05-deployment.md). Новый том PostgreSQL, демокаталог, префикс /api/v1. Выполнены HTTP-запросы к app. Для операций покупателя используйте Bearer из T-7. Для T-11 создайте второй заказ повтором T-8 и T-9. В пути подставляйте возвращённый id заказа.

| Код и сценарий | Исходные данные и действие | Ожидается | Получено |
|---|---|---|---|
| T-4 · FR-1 / US-1 | GET /components?category=cpu | Только процессоры | 7 позиций, все с category.slug=cpu |
| T-5 · FR-2 / US-2 | GET /builds/1 | ПК с деталями и ценой | 200, Старт 1080p, есть Ryzen 5 5600, 70420.00 |
| T-6 · FR-2 / US-2 | GET /builds/999999 | Ошибка без карточки | 404 build_not_found |
| T-1 · FR-3 / US-3 | POST /configurator/check, [первый пример](interface-contract.md) | Совместимо, неполно, 9990.00 | 200, true, false, 9990.00 |
| T-2 · FR-3 / US-3 | Та же операция с ID 999999 | Отказ без расчёта | 404 component_not_found, ID 999999 |
| T-7 · FR-4 / US-4 | POST /auth/register и /auth/login с одинаковыми email и password из US-4, GET /users/me | Email совпадает | Совпал для нового адреса @example.com |
| T-7а · FR-4 / US-4 | GET /users/me без токена | Отказ | 401 not_authenticated |
| T-8 · FR-5 / US-5 | POST /cart/items с {"build_id":1,"quantity":1}, затем GET /cart | Одна сборка 1 | build.id=1, quantity=1 |
| T-9 · FR-6 / US-6 | POST /orders с {"contact_name":"Test User","contact_phone":"+79990000001","delivery_address":"Test street 1"}, затем GET /cart | Новый заказ по цене ПК, пустая корзина | new, 70420.00, items корзины пуст, остаток детали 1 с 24 до 23 |
| T-10 · FR-7 / US-7 | POST /orders/{id}/cancel, GET /components/1 | Отмена и возврат единицы | cancelled, stock_quantity снова 24 |
| T-11 · FR-8 / US-8 | Администратор отправляет PATCH /admin/orders/{id}/status с {"status":"confirmed"}. Покупатель делает GET /orders/{id} | Подтверждение и второй статус | confirmed, две записи status_history |

Команда `docker compose run --build --rm -T tests` завершилась с кодом 0. Пройдено 67 тестов, одно предупреждение об устаревшем импорте OpenTelemetry в FastAPI. HTTP-проверки таблицы выполнены отдельно от pytest.
