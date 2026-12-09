# Price Tags — Конструктор ценников и генератор A4 PDF

Backend + Frontend сервис для настройки шаблонов ценников, управления каталогом товаров и тарифов, генерации QR-кодов и формирования готовых к печати **A4 PDF** с автоматическим переносом на следующие страницы.

- **Живой деплой (AWS + HTTPS):** https://kcelltask.duckdns.org
- **Публичная страница товара по QR (пример):** https://kcelltask.duckdns.org/p/samsung-galaxy-s25-fe-128-white

---

## Возможности

- **Настраиваемые шаблоны без изменения кода (`src/templates/`):** произвольное количество шаблонов в БД с размерами ценника в миллиметрах (`width_mm`, `height_mm`, `margin_mm`, `gap_mm`), цветами и элементами `rect`, `text`, `qr`. В поставке идут 2 готовых шаблона в `templates_seed/` (`Activ Стандарт 64×92` — 9 шт./A4 и `Компакт Горизонтальный 95×65` — 8 шт./A4).
- **Генерация A4 PDF и QR-кодов (`src/rendering/`, `src/price_tags/`):**
  - чистый Python-модуль рендеринга на `ReportLab` + `qrcode` + шрифт `DejaVuSans.ttf` (полная поддержка кириллицы и символа `₸`);
  - автоматический расчёт сетки A4 (`210 × 297 мм`) и перенос на любое количество страниц;
  - кэширование QR-кодов в памяти (без временных файлов на диске) и защита лимитами (`max_copies_per_item=500`, `max_tags_per_request=5000`);
  - поддержка генерации по `offer_id`, по произвольной паре `product_id + tariff_id`, а также по сырому JSON в формате `samples/products.json`.
- **Каталог и гибкая привязка тарифов (`products`, `tariffs`, `product_tariffs`):**
  - один товар может иметь несколько тарифов;
  - архивные тарифы (`is_active=false`) автоматически скрываются из активных предложений;
  - расчёт цены с тарифом (`override` или `price_without_tariff + price_surcharge`) и рассрочки (`ceil(price / months)`).
- **Авторизация и роли (`auth`, `users`):**
  - `Argon2id` хеширование паролей (`asyncio.to_thread`) + фиктивный хеш против timing-атаки;
  - `ES256` JWT в `httpOnly` cookie `access_token` (роль и `is_active` всегда перечитываются из БД);
  - идемпотентный сид первого администратора, шаблонов и примеров товаров при старте приложения.
- **Фронтенд (React + TypeScript + Vite):**
  - точное превью PDF-ценника 1-в-1 по выбранному JSON-шаблону без скачивания PDF;
  - пакетная генерация и скачивание A4 PDF;
  - публичные страницы товаров `/p/<slug>` (куда ведут QR-коды) с ценами без тарифа и переключением всех доступных тарифов.

---

## Стек

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.0 (async), Alembic, Pydantic v2, PostgreSQL (`asyncpg`), `argon2-cffi`, `PyJWT` + `cryptography`, `ReportLab`, `qrcode`, `Pillow`.
- **Frontend:** React 19, TypeScript, Vite, Nginx.
- **Инфраструктура:** Docker, Docker Compose, Caddy (автоматический HTTPS Let's Encrypt).
- **Тесты:** `pytest`, `pytest-asyncio`, `httpx`, `aiosqlite`.

---

## Структура проекта

```text
.
├── src/
│   ├── core/             # Конфиг (pydantic-settings), БД-сессии, исключения и exc_handlers
│   ├── auth/             # Регистрация, вход/выход, сид админа
│   ├── users/            # Модель User, GET /users/me, GET /users (admin)
│   ├── products/         # Товары (чистый каталог без привязки к тарифам)
│   ├── tariffs/          # Тарифы (минуты, ГБ, is_active)
│   ├── product_tariffs/  # Связи товар ↔ тариф, расчёт цен/рассрочки, публичная страница /public/products/{slug}
│   ├── templates/        # JSON-шаблоны ценников (CRUD + автосид из templates_seed/)
│   ├── rendering/        # Изолированный движок генерации QR PNG и многостраничного A4 PDF
│   ├── price_tags/       # Эндпоинты POST /price-tags/pdf и GET /price-tags/qr
│   ├── utils/            # ServicesContainer (DI), Argon2 hasher, ES256 JWT
│   ├── fonts/            # DejaVuSans.ttf
│   └── main.py           # FastAPI app + lifespan (сид админа, шаблонов, примеров)
├── frontend/             # React + TypeScript + Vite + Nginx Dockerfile
├── samples/              # samples/products.json — примеры 3 товаров
├── templates_seed/       # Готовые JSON-шаблоны ценников
├── alembic/              # Миграции БД
├── docker/               # entrypoint.sh (автогенерация ES256 ключей + миграции) и Caddyfile
├── tests/                # 28 автотестов (auth, RBAC, catalog, templates, PDF, QR)
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Быстрый запуск через Docker Compose

1. Создайте `.env` на основе [.env.example](.env.example):
   ```bash
   cp .env.example .env
   ```
2. Запустите сервисы:
   ```bash
   docker compose up -d --build
   ```
   При первом запуске контейнер `backend` автоматически:
   - сгенерирует EC-ключи (`ES256`) в volume `/app/certs`;
   - применит миграции `alembic upgrade head`;
   - создаст первого администратора, 2 шаблона ценников из `templates_seed/` и примеры товаров/тарифов из `samples/products.json`.

3. Откройте в браузере:
   - **Frontend:** http://localhost:3000
   - **Swagger API:** http://localhost:8000/docs
   - **Healthcheck:** http://localhost:8000/health

   Логин администратора по умолчанию (из `.env.example`): `admin@example.com` / `ChangeMeAdmin123!`.

### Деплой с HTTPS (AWS EC2 + Caddy)

В `.env` на сервере задайте домен и продакшен-параметры (порты `80` и `443` должны быть открыты в Security Group):
```env
ENVIRONMENT=prod
DOMAIN=your-domain.duckdns.org
RENDER__PUBLIC_FRONTEND_URL=https://your-domain.duckdns.org
CORS_ORIGINS=["https://your-domain.duckdns.org"]
POSTGRES_PASSWORD=<strong-db-password>
ADMIN__PASSWORD=<strong-admin-password>
```
После `docker compose up -d --build` Caddy автоматически выпустит сертификат Let's Encrypt и включит HTTPS с `Secure`-cookie.

---

## Локальный запуск (без Docker)

### Backend
```bash
python -m venv venv
# Windows: .\venv\Scripts\activate
# Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
```

Создайте `.env` из `.env.example` (укажите локальный PostgreSQL) и сгенерируйте ключи `certs/private_key.pem` и `certs/public_key.pem`, затем выполните миграции и запустите сервер:
```bash
alembic upgrade head
uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend
```bash
cd frontend
npm ci
npm run dev
```
Фронтенд поднимется на http://127.0.0.1:3000 (проксирует `/api/*` на `http://127.0.0.1:8000`).

---

## Основные API-эндпоинты

| Метод и путь | Доступ | Описание |
| --- | --- | --- |
| `POST /auth/register` | Публичный | Регистрация пользователя (всегда роль `user`) |
| `POST /auth/login` | Публичный | Вход, установка `httpOnly` cookie `access_token` |
| `POST /auth/logout` | Авторизованный | Удаление cookie `access_token` |
| `GET /users/me` | Авторизованный | Текущий пользователь |
| `GET /users` | `admin` | Список всех пользователей |
| `GET/POST/PATCH/DELETE /products` | чтение: auth, запись: `admin` | Каталог товаров (`DELETE` — архивация) |
| `GET/POST/PATCH/DELETE /tariffs` | чтение: auth, запись: `admin` | Тарифы (`DELETE` — архивация) |
| `GET/POST/PATCH/DELETE /product-tariffs` | чтение: auth, запись: `admin` | Предложения «товар + тариф» с расчётом цен и рассрочки |
| `GET /public/products/{slug}` | Публичный | Публичная карточка товара и всех его активных тарифов (для QR) |
| `GET/POST/PATCH/DELETE /templates` | чтение: auth, запись: `admin` | Настраиваемые JSON-шаблоны ценников в миллиметрах |
| `POST /price-tags/pdf` | Авторизованный | Генерация A4 PDF по шаблону и списку товаров/копий |
| `GET /price-tags/qr?data=...` | Авторизованный | Генерация PNG QR-кода |
| `GET /health` | Публичный | Проверка работоспособности сервиса |

### Пример запроса `POST /price-tags/pdf`

```json
{
  "template_id": 1,
  "items": [
    {
      "product_id": 1,
      "tariff_id": 1,
      "installment_months": 6,
      "copies": 10
    },
    {
      "product": {
        "id": "samsung-galaxy-s25-fe-128-white",
        "name": "Samsung Galaxy S25 FE 5G White, 128 GB",
        "currency": "KZT",
        "price_without_tariff": 414990,
        "price_with_tariff": 414996,
        "installment": { "monthly_payment": 69166, "months": 6 },
        "tariff": { "minutes_to_other_networks": 120, "internet_gb": 30 },
        "qr_data": "https://activ.kz/shop/shorturl/yvFZiX/"
      },
      "copies": 3
    }
  ]
}
```

Доступные плейсхолдеры в текстовых элементах шаблона: `{name}`, `{currency}`, `{currency_symbol}`, `{price_without_tariff}`, `{price_with_tariff}`, `{installment_monthly}`, `{installment_months}`, `{tariff_name}`, `{tariff_minutes}`, `{tariff_internet_gb}`, `{qr_data}`.

---

## Тесты

Тесты используют изолированную тестовую SQLite БД (`sqlite+aiosqlite`) и автоматически генерируют временную EC-пару — их можно запускать на чистом клоне без `.env`, PostgreSQL и папки `certs/`:

```bash
# Локально
pytest -v

# Внутри Docker-контейнера
docker compose exec backend pytest -v
```

Покрыто **28 тестов**: регистрация/валидация/дубликаты, вход и timing-safe обработка ошибок, истёкшие/битые токены, RBAC (`user` vs `admin`), перечитывание роли и `is_active` из БД, CRUD товаров/тарифов/связок и расчёт рассрочки, публичная страница по QR, шаблоны и многостраничная генерация A4 PDF + лимиты.
