Write docs/device-registry.md for a new project: a device registry for the scanner devices our
company has in the field. Do not write any code. Keep it to one page, in Markdown, with exactly
these sections in this order:

1. "Problem": scanner devices work in several cities; nobody can say quickly which devices exist,
   their network address and whether they work; the registry is the one place that lists them.
2. "Users": a table with three rows: Operations team (the list, which devices are degraded or
   offline), Site team (register a new device when it is installed), Developers (a small service
   they run on a laptop with one command).
3. "Data": a table with the columns Field, Example, Rule and four rows: device number (D-001,
   unique), device name (scanner-pune-01), IP address (10.20.1.11, a valid IPv4 address), health
   status (healthy, one of healthy, degraded, offline).
4. "Parts": web UI (one HTML page, device table, count per health status), back end (Python with
   FastAPI, a JSON API the UI calls), database in Phase 2 (PostgreSQL); everything in containers,
   started with Docker Compose.
5. "Plan in phases": a table with the columns Phase, Scope, Done when. Phase 1: registry container
   in Docker Compose, devices from a sample CSV file, UI and back end, no database; done when
   docker compose up shows the devices at http://localhost:8000. Phase 2: devices in PostgreSQL in
   its own container, the CSV imported once, a form in the UI to register a device; done when a
   device registered in the form is in the database and survives a restart. Add the line: each
   phase ends with its documentation, a commit and a Git tag (v1, v2).
6. "Out of scope for now": logins and access control; AWS (the registry runs on the laptop first).
7. "Open questions": "None for Phase 1."

Do not commit.
