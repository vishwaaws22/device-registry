# Phase 1: registry container with a CSV file

Status: built. Tag `v1`.

## What was built

- A FastAPI back end that reads the devices from `data/devices.csv` on every request (no database).
- A static HTML page at `/` with the device table and a count per health status.
- One Docker image with two targets: `runtime` (the web application) and `test` (the tests).
- `compose.yaml` that starts the registry and mounts `./data` read-only.

## Files

| File | What it is |
|---|---|
| `compose.yaml` | service `registry` (port 8000, `./data:/data:ro`, `restart: unless-stopped`); service `registry-test` in the profile `test` |
| `data/devices.csv` | 25 sample devices: `device_number,device_name,ip_address,health_status` |
| `services/registry/Dockerfile` | targets `runtime` and `test`, `python:3.12-slim`, non-root user, health check |
| `services/registry/requirements.txt` | FastAPI and uvicorn |
| `services/registry/requirements-dev.txt` | pytest and httpx, for the `test` target |
| `services/registry/app/main.py` | the API: `/health`, `/api/devices`, `/api/devices/{device_number}`, `/` |
| `services/registry/app/static/index.html` | the UI |
| `services/registry/tests/test_api.py` | 4 tests with a temporary CSV |

## API

| Method and path | Returns |
|---|---|
| `GET /health` | `{"status": "ok", "source": "csv", "devices": 25}` |
| `GET /api/devices` | all devices as a JSON list |
| `GET /api/devices/{device_number}` | one device, or 404 |
| `GET /` | the UI |

## Run and test

```bash
docker compose up -d --build                           # build and start
docker compose ps                                      # registry: Up (healthy)
curl -s http://localhost:8000/health                   # {"status":"ok","source":"csv","devices":25}
docker compose --profile test run --rm registry-test   # 4 passed
docker compose down                                    # stop and remove the container
```

The CSV is mounted, not copied into the image: edit `data/devices.csv` and the next request shows
the change, without a rebuild. The mount is read-only, so the application cannot change the file.
