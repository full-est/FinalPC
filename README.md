# FinalPC — интернет-магазин и конфигуратор ПК «под ключ»

Магазин готовых компьютеров с конфигуратором: выбор комплектующих с проверкой совместимости и мгновенным расчётом цены, корзина, заказы, личный кабинет и админ-панель.

| Часть | Стек | Документация |
|---|---|---|
| `backend/` | FastAPI, SQLAlchemy 2 (async), PostgreSQL, Alembic | [backend/README.md](backend/README.md) |
| `frontend/` | React, TypeScript, Vite | [frontend/README.md](frontend/README.md) |

## Быстрый старт

Из корня проекта с запущенным Docker и Compose 2.24 или новее выполните

```bash
docker compose up -d --build --wait
```

- [Магазин](http://localhost:5173) использует реальный API через Nginx.
- [Swagger](http://localhost:8000/docs) и [проверка API через фронтенд](http://localhost:5173/api/v1/health).
- Для других портов задайте WEB_PORT, API_PORT и DB_PORT в корневом .env. По умолчанию используются 5173, 8000 и 55432.
- При запуске применяются миграции. На пустой базе загружаются 8 категорий, 46 комплектующих и 6 ПК. Для запуска без демо-каталога задайте SEED_DEMO=false. Существующий каталог сохраняется.
- Гости могут собрать корзину. Для оформления заказа и сохранения конфигурации нужен аккаунт. После входа позиции из браузера переносятся в серверную корзину.

Для входа в админку создайте администратора через CLI. Укажите свой email и пароль. Если аккаунт уже зарегистрирован, он получит роль администратора и сохранит свой прежний пароль.

```bash
docker compose exec backend python -m src.cli create-admin --email YOUR_EMAIL --password YOUR_PASSWORD
```

Команда `docker compose down` остановит сервисы и сохранит данные. Для запуска Vite отдельно поднимите только API и БД через `docker compose up -d --build --wait backend`, затем запустите `npm ci` и `npm run dev` в frontend.

Для локальной разработки .env необязателен. Перед публикацией задайте уникальные POSTGRES_PASSWORD в корневом .env и JWT_SECRET_KEY в backend/.env. Подключение к БД внутри Compose настраивается корневым .env. Сервисы привязаны к 127.0.0.1.

[Исходный аудит API](docs/integration-audit.md) описывает состояние до подключения фронтенда.

## CI/CD

GitHub Actions проверяет pull request и main. После pytest workflow собирает Compose, проверяет Alembic и запускает Playwright в Chromium. Браузерные тесты создают заказы и меняют демо-товары. Запускайте их только в отдельном тестовом проекте.

Для main архив finalpc.tar.gz в Actions содержит проверенные образы Linux amd64, Compose и каталог. Для ручной установки распакуйте архив в отдельный каталог, выполните `docker load -i images.tar` и `docker compose -p finalpc up -d --no-build --pull never --wait`.

Автовыкладка отключена по умолчанию. Для её включения на Linux-сервере с Docker Compose подготовьте ~/finalpc/.env с POSTGRES_PASSWORD и ~/finalpc/backend/.env с JWT_SECRET_KEY длиной от 32 символов. Настройте внешний HTTPS-прокси на 127.0.0.1:5173. В GitHub Environment production добавьте секреты DEPLOY_TARGET (user@host), DEPLOY_SSH_KEY (закрытый ключ) и DEPLOY_KNOWN_HOSTS (проверенная запись сервера). Затем задайте переменную репозитория DEPLOY_ENABLED=true. Деплой использует проект finalpc и отключает демо-данные. Миграции выполняются автоматически, перед обновлением сохраняйте резервную копию БД.
