# Inventory & Shipment Tracking API

A backend API modeling a real operational workflow: warehouses and products,
orders that reserve stock, and shipments that fulfill them. Built with
FastAPI, PostgreSQL, and SQLAlchemy, with role-based access control and a
transactional order flow that won't let stock go negative.

This isn't a CRUD tutorial with the domain swapped out. The domain (product
stock, order fulfillment) is one I actually work with day to day as an
Operations Lead, and the interesting engineering problem in it, "what
happens if two orders try to claim the same last unit of stock at the same
time", is a real constraint the code has to handle, not a hypothetical.

## Architecture

```
app/
├── core/           # config, database session, security (JWT/hashing), RBAC dependency
├── models/         # SQLAlchemy ORM models (the source of truth for schema)
├── schemas/        # Pydantic request/response contracts (deliberately separate from models)
├── services/        # Business logic that doesn't belong in a route handler
├── routers/        # FastAPI route handlers, thin — they validate, call a service, return
└── main.py         # App assembly: wires routers together

alembic/            # Database migrations (tracked, not auto-generated at runtime)
tests/              # pytest suite, one file per concern
```

**Why routers are thin and services aren't:** a route handler's job is to
translate HTTP into a function call and a function call back into HTTP. The
actual rule that stock can't go negative, and that a multi-item order is
all-or-nothing, lives in `services/inventory_service.py`, not in
`routers/orders.py`. That split is what makes the stock logic unit-testable
without spinning up HTTP at all, and it's what stops "just one more `if`"
from accumulating in a route handler until it's unreadable.

## Role-based access control

Three roles, modeled after how an operations team is actually structured:

| Role       | Can do |
|------------|--------|
| `viewer`   | Read everything (products, orders, shipments) |
| `ops_lead` | Everything a viewer can, plus create orders and manage shipments |
| `admin`    | Everything, plus manage the product/warehouse catalog |

Enforced via a single `require_role(minimum_role)` dependency
(`app/core/deps.py`) that every protected route declares, e.g.:

```python
@router.post("/products", dependencies=[Depends(require_role(Role.ADMIN))])
```

Roles rank rather than match exactly, so an admin satisfies an `ops_lead`
requirement automatically, adding a role in the middle of the hierarchy later
doesn't require touching every existing route.

## The transactional core: order creation

This is the part of the project worth walking through in an interview.

When an order is created with multiple line items, `create_order_with_items`
(`app/services/inventory_service.py`) does the following, as one database
transaction:

1. Locks each referenced product row (`SELECT ... FOR UPDATE`) before reading
   its stock. Without this, two concurrent requests could both read "10 in
   stock," both approve an order for 8, and both commit, leaving the real
   count at -6. The lock forces the second request to wait for the first
   transaction to finish, so it re-reads the *post-decrement* number before
   deciding.
2. Checks requested quantity against on-hand stock for every item.
3. If any single item fails (insufficient stock, or a product that doesn't
   exist), the entire order rolls back, no partial order where some items
   got reserved and others didn't.
4. Snapshots the unit price onto the `OrderItem` at creation time, so a
   later price change on the product doesn't retroactively change the value
   of past orders.

This is tested directly in `tests/test_orders.py`, including a test that
deliberately fails the second item in a multi-item order and asserts the
first item's stock was *not* decremented.

## Security notes (mapped to OWASP API Security Top 10)

| Risk | What this project does about it |
|------|----------------------------------|
| **Broken Object Level Authorization** | Every list/detail endpoint filters through the authenticated user's role; there's no endpoint that returns another user's private data by ID guesswork. |
| **Broken Authentication** | Passwords hashed with bcrypt (never stored or logged in plaintext). Login returns a generic "incorrect username or password" for both a wrong username *and* a wrong password, so the API doesn't let an attacker enumerate valid usernames. |
| **Broken Object Property Level Authorization** | `ProductUpdate`'s schema deliberately excludes `quantity_on_hand` — stock can only change through the order flow, never a direct field edit, so there's always an auditable order behind a stock change. |
| **Unrestricted Resource Consumption** | Every list endpoint is paginated (`page`, `page_size`, capped at 100) rather than returning unbounded result sets. |
| **Broken Function Level Authorization** | `require_role` is applied per-route, not just checked ad hoc inside handlers, so a new endpoint can't accidentally ship without a permission check. |
| **Server-Side Request Forgery** | Not applicable, this API doesn't fetch arbitrary user-supplied URLs. |
| **Security Misconfiguration** | Secrets (JWT signing key, DB credentials) are read from environment variables via `app/core/config.py`, never hardcoded; `.env` is gitignored; `.env.example` documents what's required without real values. |
| **Injection** | All queries go through SQLAlchemy's parameterized query builder, no raw string-interpolated SQL anywhere in the codebase. |
| **Improper Inventory Management** | (Ironic naming clash with this project's own domain, but in the OWASP sense:) API version is explicit in `main.py`, and this README documents every endpoint's intended access level. |
| **Unsafe Consumption of APIs** | Not applicable, this API doesn't call out to third-party APIs. |

## Known limitations

Being upfront about these, since a project that pretends to have no
tradeoffs is less convincing than one that names them:

- **Tests run against SQLite, not Postgres.** This keeps tests fast and
  dependency-free, but it means the row-locking behavior in
  `with_for_update()` isn't actually exercised under concurrency in CI,
  SQLite ignores that clause entirely. The lock only does real work against
  Postgres (used in `docker-compose.yml`), which is what production runs.
- **Registration is open and accepts a role.** `/auth/register` lets anyone
  create an account with any role, including `admin`. A production version
  would make registration create `viewer`-only accounts, with role changes
  restricted to an existing admin via a separate endpoint.
- **No refresh tokens.** Access tokens expire after 30 minutes with no
  refresh flow, meaning a real frontend would need to re-prompt for login.
  A refresh-token flow was scoped out to keep this project focused on the
  inventory/order domain rather than becoming an auth-system demo.
- **`bcrypt` is pinned to 4.0.1**, not the newest release. `passlib`'s
  backend self-test currently breaks against `bcrypt>=4.1` due to a stricter
  72-byte check that changed between releases, a real, current compatibility
  issue between the two libraries, not a workaround invented for this
  project.

## Running it locally

**With Docker (recommended, matches production):**
```bash
docker compose up --build
```
This starts Postgres, runs migrations, and starts the API at
`http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

**Without Docker (SQLite, faster for quick iteration):**
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # defaults to SQLite, no edits needed
alembic upgrade head
uvicorn app.main:app --reload
```

**Running tests:**
```bash
pytest tests/ -v
```

## Example flow

```bash
# Register an admin
curl -X POST localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "admin1", "password": "supersecret1", "role": "admin"}'

# Log in
curl -X POST localhost:8000/auth/login \
  -d "username=admin1&password=supersecret1"
# -> { "access_token": "...", "token_type": "bearer" }

# Create a warehouse, product, and order using that token
# (see /docs for the full interactive request/response shapes)
```

## Tech stack

- **FastAPI** — async-capable, automatic OpenAPI docs, first-class Pydantic integration
- **PostgreSQL** — production database (SQLite for local dev/tests only)
- **SQLAlchemy 2.0** — ORM, using the modern `Mapped[]` typed-column style
- **Alembic** — versioned schema migrations
- **JWT (python-jose) + passlib/bcrypt** — auth
- **pytest** — test suite, 15 tests covering auth, RBAC boundaries, and the transactional order flow
- **Docker + docker-compose** — local dev environment matching production
- **GitHub Actions** — CI running the full test suite on every push

## About

Built by **Bria** ([briakgodfrey](https://github.com/briakgodfrey)), a
Computer Science student (B.S., graduating August 2026, cybersecurity
concentration) working toward backend engineering with an eye toward
application security. This project is the "standard CRUD API" complement to
a security-focused project in progress; the two are meant to be read
together as evidence of both halves of that path.
