# Расчёт сборки · CR-1

[Карта функций](00-project.md) · [Последовательность US-3](diagrams/check.png) · [Решение](02-validation.md)

```mermaid
flowchart TD
    C[Клиент] --> R[FastAPI и Pydantic]
    R --> S[ConfiguratorService.check]
    S --> A[Репозитории деталей и категорий]
    A --> DB[(PostgreSQL)]
    S --> K[CompatibilityChecker.check]
    S --> P[calculate_build_price]
    S -. CR-1 при запросе оценки .-> Q[Минимумы по категориям]
    Q -.-> DB
    S --> O[ConfigurationCheckResult]
    O --> C
```

Сплошные линии показывают текущий вызов. Пунктиром отмечено расширение для следующей версии.

1. [Маршрут](../backend/src/api/configurator/router.py) принимает ConfigurationCheckRequest из [схем](../backend/src/api/configurator/schemas.py). В CR-1 здесь появятся входной флаг и поле ответа. Для обычного вызова потребуется исключать отсутствующее поле при сериализации, сохраняя явный null для недоступной оценки.
2. [Сервис](../backend/src/api/configurator/service.py) получает детали через get_many_detailed, исключает неактивные и прерывает обработку при недостающих ID. [Правила](../backend/src/api/configurator/compatibility.py) определяют пропуски по обязательным категориям.
3. [calculate_build_price](../backend/src/api/builds/pricing.py) складывает произведения цен на количества. Вызов из конфигуратора не передаёт sale_price. Сумма не зависит от числа отсутствующих категорий.
4. Для CR-1 после проверки состава сервис сможет вызвать новый метод [репозитория](../backend/src/api/catalog/repository.py) с кодами недостающих категорий. Сервис сверит множество групп с запрошенным и вернёт оценку отдельно. Новые таблицы не нужны.
