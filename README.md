# Bookstore

[![CI](https://github.com/Qubozaur/bookstore/actions/workflows/ci.yml/badge.svg)](https://github.com/Qubozaur/bookstore/actions/workflows/ci.yml)

Management system for a small bookstore: catalog, inventory, point-of-sale checkout and sales reports.

The core problem is the one every shop has: **stock must stay correct**. Two sellers must not be able to sell
the last copy of a book at the same time, and every change in stock has to be traceable to a person and a reason.

Built with **FastAPI, SQLAlchemy 2, MySQL 8, Redis, Alembic, JWT, pytest, React 19 + TypeScript, Docker Compose and GitHub Actions**.

## Features

- **Catalog**: books, authors and categories, ISBN-10/ISBN-13 validated by checksum, search with pagination
- **Inventory**: deliveries and manual adjustments, full stock history per book (who, when, why)
- **Point of sale**: multi-item checkout that either completes as a whole or changes nothing
- **Reports**: sales summary for a date range, bestsellers, low-stock list
- **Users and roles**: admins manage the catalog, stock and accounts; sellers sell and see reports
- **Frontend**: React app with a catalog browser, checkout screen, sales history and reports
- Request ID and response time logged for every request, `/api/health` checks the database and Redis

## Design decisions

**Checkout cannot oversell.**
A sale locks the rows of all books in the cart (`SELECT ... FOR UPDATE`), always in the same order (by ID),
so two concurrent checkouts are serialised and cannot deadlock each other. Stock is checked and decreased
inside the same transaction. If any item is missing, inactive or out of stock, the whole sale is rolled back.
Prices are always read from the database, never taken from the client.

**Stock has an audit trail.**
The current quantity lives on the book, but every change (delivery, adjustment, sale) is also written to
`stock_movements` together with the user and an optional note. Adjustments use the same row lock and
cannot push stock below zero.

**Catalog cache with one-step invalidation.**
Catalog reads use cache-aside in Redis. Every cache key contains the value of a `catalog:version` counter,
so any write invalidates the whole catalog with a single `INCR`, without scanning keys. Old entries simply
expire on their TTL.

**Login rate limiting.**
A fixed window per IP address and e-mail (5 attempts per minute by default) built on `SET NX` + `INCR` in a
pipeline. Too many attempts return `429` with a `Retry-After` header.

**Bestsellers in a sorted set.**
Each sale increments a Redis `ZSET`. If the key is missing (e.g. after a Redis restart), the ranking is rebuilt
from `sale_items` in MySQL, which stays the source of truth.

**Redis is optional at runtime.**
Every Redis call fails open: if Redis is down, the catalog is read straight from the database and logins still
work. The problem is logged and reported by `/api/health` instead of taking the shop offline.

**Money is never a float.**
Prices and totals are `DECIMAL(10, 2)` in the database and `Decimal` in Python.

**Secure defaults.**
Passwords hashed with bcrypt, JWT access tokens, admin-only endpoints guarded by a dependency.
Docker Compose refuses to start without secrets in `.env`, all ports are bound to `127.0.0.1`,
and the backend container runs as a non-root user.

## Project structure

```
backend/
  app/
    routers/      HTTP layer: request/response models, status codes, permissions
    services/     business logic: sales, inventory, reports, books
    cache.py      catalog cache-aside
    rate_limit.py login rate limiting
    cli.py        create-admin, seed-demo, rebuild-bestsellers
  migrations/     Alembic
  tests/          pytest
frontend/
  src/api/        typed API client
  src/auth/       login state and protected routes
  src/pages/      catalog, books, checkout (POS), sales, reports, users
docker-compose.yml
```

## Running with Docker

Requirements: Docker with Docker Compose.

1. Create the `.env` file and fill in every secret:

   ```bash
   cp .env.example .env
   python -c "import secrets; print(secrets.token_urlsafe(32))"   # run once per secret
   ```

2. Start everything (migrations run automatically when the backend starts):

   ```bash
   docker compose up -d --build
   ```

3. Create the first admin and, optionally, load demo books:

   ```bash
   docker compose exec backend python -m app.cli create-admin --email admin@example.com --name "Admin"
   docker compose exec backend python -m app.cli seed-demo
   ```

| Service | URL |
|---|---|
| Frontend | http://localhost:8080 |
| API docs (Swagger) | http://localhost:8000/api/docs |
| Health check | http://localhost:8000/api/health |

## Local development

Start only the database and Redis in Docker, run the rest locally:

```bash
docker compose up -d db redis

cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload

cd ../frontend
npm install
npm run dev          # http://localhost:5173, /api is proxied to the backend
```

The backend reads `DATABASE_URL` and `REDIS_URL` from `.env` in the project root.

## Tests

```bash
cd backend
uv run pytest        # 46 tests, SQLite + fakeredis, no services needed
uv run ruff check .
```

The same tests run against real MySQL when `TEST_DATABASE_URL` is set:

```bash
TEST_DATABASE_URL="mysql+pymysql://bookstore:<password>@127.0.0.1:3306/bookstore_test" uv run pytest
```

GitHub Actions runs on every push and pull request: Ruff and the test suite on SQLite, the same tests
against a MySQL 8.4 service container, ESLint and a production build of the frontend, and finally
a build of both Docker images.

## API overview

| Area | Endpoints |
|---|---|
| Auth | `POST /api/auth/login`, `GET /api/auth/me` |
| Books | `GET/POST /api/books`, `GET/PATCH/DELETE /api/books/{id}` |
| Authors, categories | `GET/POST /api/authors`, `PUT/DELETE /api/authors/{id}`, same for `/api/categories` |
| Inventory | `GET/POST /api/books/{id}/stock-movements` |
| Sales | `POST /api/sales`, `GET /api/sales`, `GET /api/sales/{id}` |
| Reports | `GET /api/reports/summary`, `/bestsellers`, `/low-stock` |
| Users (admin) | `GET/POST /api/users`, `PATCH /api/users/{id}` |

Full, interactive documentation is available in Swagger at `/api/docs`.
