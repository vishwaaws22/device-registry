# Troubleshooting commands

Run them in the project folder (where `compose.yaml` is).

## Is the stack up?

| Command | What it tells you |
|---|---|
| `docker compose ps` | each service: `Up (healthy)`, `Up (health: starting)`, `Exited (1)` |
| `docker compose logs registry --tail 20` | the last lines of the registry: import, requests, errors |
| `docker compose logs db --tail 20` | PostgreSQL start-up and login errors |
| `curl -s http://localhost:8000/health` | `storage` and the number of devices |
| `docker compose config` | the file as Compose reads it, with the values from `.env` filled in (shows the password: do not share the output) |

## Look into the database

```bash
docker compose exec -T db psql -U registry -d registry -c "SELECT count(*) FROM devices;"
docker compose exec -T db psql -U registry -d registry -c "SELECT * FROM devices ORDER BY registered_at DESC LIMIT 5;"
docker compose exec -T db psql -U registry -d registry -c "\d devices"
```

## Names and network

```bash
docker compose exec registry getent hosts db    # the address Compose's DNS gives the service name db
docker network ls                               # <project>_default is the stack's network
docker volume ls                                # <project>_db-data holds the database files
```

## Common faults

| Symptom | Cause | Fix |
|---|---|---|
| `required variable POSTGRES_PASSWORD is missing a value: set POSTGRES_PASSWORD in .env` | no `.env` | `cp .env.example .env` and set a password |
| `Bind for 0.0.0.0:8000 failed: port is already allocated` | another container (Phase 1, Day 6) uses port 8000 | `docker ps`, then stop that container |
| registry `Exited (1)`, log `password authentication failed for user "registry"` | `POSTGRES_PASSWORD` changed after the volume was created | put the old password back, or `docker compose down -v` (deletes the data) |
| registry log `connection refused` to `localhost:5432` | `localhost` inside a container is the container itself | use the service name `db` in `DATABASE_URL` |
| the new CSV rows do not appear | the CSV is imported only into an empty table | register through the form or the API; or `down -v` to start empty |
| `curl: (7) Failed to connect to localhost port 8000` | the registry is still waiting for `db` | `docker compose ps`; wait until `db` is `healthy` |
