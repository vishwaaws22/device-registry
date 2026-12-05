# Phase 2: PostgreSQL and the register form

Status: built. Tag `v2`.

## What changed, and why

| Change | Why |
|---|---|
| New service `db` (`postgres:18-alpine`) in `compose.yaml` | the devices must survive a restart and accept new registrations; a CSV file cannot do that safely |
| Named volume `db-data` on `/var/lib/postgresql` | the database files live outside the container; `docker compose down` keeps them, `down -v` deletes them |
| `registry` waits for `db` (`depends_on`, `condition: service_healthy`) | without it the registry starts before PostgreSQL accepts connections and fails |
| `DATABASE_URL` uses the host name `db` | Compose's DNS resolves service names; container IP addresses change on every start |
| Password from `.env` (`POSTGRES_PASSWORD`) | no secret in `compose.yaml` or in Git; `.env.example` is the template |
| `app/store.py`: `PostgresStore` and `MemoryStore` | the stack uses PostgreSQL; the tests run without a database |
| CSV imported once, on the first start | `data/devices.csv` is now only the seed; the table is the source of truth |
| `POST /api/devices` with checks (all fields, IPv4, status) | the site team registers devices; bad input gets 422, a duplicate 409 |
| Form "Register a device" in the UI | the same call from the browser |

## Files

| File | Change |
|---|---|
| `compose.yaml` | `db` service, `db-data` volume, `depends_on`, `DATABASE_URL`, `SEED_CSV` |
| `.env.example` | `POSTGRES_PASSWORD=change-me` |
| `services/registry/requirements.txt` | `psycopg[binary]` |
| `services/registry/app/store.py` | new |
| `services/registry/app/main.py` | store, CSV import on start, `POST /api/devices`, `storage` in `/health` |
| `services/registry/app/static/index.html` | the form |
| `services/registry/tests/test_api.py` | 8 tests with the memory store |

## Table

```sql
CREATE TABLE IF NOT EXISTS devices (
    device_number TEXT PRIMARY KEY,
    device_name   TEXT NOT NULL,
    ip_address    TEXT NOT NULL,
    health_status TEXT NOT NULL CHECK (health_status IN ('healthy', 'degraded', 'offline')),
    registered_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## Run and test

```bash
cp .env.example .env                                   # then set your own POSTGRES_PASSWORD
docker compose up -d --build
docker compose logs registry | grep imported           # imported 25 devices from /data/devices.csv
curl -s http://localhost:8000/health                   # {"status":"ok","storage":"postgresql","devices":25}
docker compose --profile test run --rm registry-test   # 8 passed
```

More checks: `docs/troubleshooting-commands.md`.
