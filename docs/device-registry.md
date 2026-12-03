# Device registry

## Problem

Our scanner devices work in the field, in several cities. Today nobody can answer quickly which
devices exist, where they are on the network and whether they work. A device registry is the one
place that lists every device with its address and its health.

## Users

| User | Needs |
|---|---|
| Operations team | the list of devices, which ones are degraded or offline |
| Site team | to register a new device when it is installed |
| Developers | a small service they can run on a laptop with one command |

## Data

One record per device:

| Field | Example | Rule |
|---|---|---|
| device number | `D-001` | unique |
| device name | `scanner-pune-01` | |
| IP address | `10.20.1.11` | a valid IPv4 address |
| health status | `healthy` | one of `healthy`, `degraded`, `offline` |

## Parts

- **Web UI**: one HTML page with the device table and a count per health status.
- **Back end**: Python with FastAPI; a JSON API that the UI calls.
- **Database** (Phase 2): PostgreSQL.

Everything runs in containers, started with Docker Compose.

## Plan in phases

| Phase | Scope | Done when |
|---|---|---|
| 1 | Registry container in Docker Compose; devices from a sample CSV file; UI and back end; no database | `docker compose up` shows the devices at `http://localhost:8000` |
| 2 | Devices in PostgreSQL (its own container); the CSV imported once; a form in the UI to register a device | a device registered in the form is in the database and survives a restart |

Each phase ends with its documentation, a commit and a Git tag (`v1`, `v2`).

## Out of scope for now

- Logins and access control.
- AWS (the registry runs on the laptop first).

## Open questions

- None for Phase 1.
