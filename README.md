 is showing failed to load page# Device API

A small FastAPI modular monolith with route, service, repository, and event responsibilities. Device records and alerts are stored in SQLite at `netpulse.db` and persist across server restarts.

## Run NetPulse

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

API documentation is available at `http://127.0.0.1:8000/docs`.

## React Dashboard

Keep the FastAPI server running in one terminal. In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://127.0.0.1:5173`). Vite proxies `/api` requests to FastAPI on port 8000, so no separate CORS configuration is needed. Run `npm run build` in `frontend/` to verify the production bundle.

Device registration accepts `name`, `device_type` (`router`, `switch`, or `server`), and an IPv4 `ip_address`; `status` is optional and defaults to `online`. The API generates `device_id`. The inventory endpoint supports combined filters, for example:

```text
GET /devices?search=Chennai&status=online&device_type=router
```

Search matches device name or IP address, case-insensitively.
Registering an IP address that is already in use returns HTTP 409.

## Advanced SQLite Analytics

`GET /analytics/devices` reports device totals, per-type online/offline counts, alert totals, alert counts per device, repeat-alert devices, and each device's latest alert. The query layer uses an outer join so devices without alerts remain visible, an inner join with `GROUP BY`/`HAVING` for repeat offenders, and a `ROW_NUMBER()` subquery ordered by timestamp and alert ID for latest events.

The alert analytics use `ix_alerts_device_timestamp_latest` on `(device_id, timestamp DESC, id DESC)`. `EXPLAIN QUERY PLAN` showed the prior left join building an automatic index and the latest-alert query sorting in a temporary B-tree; with the covering index, joins use the permanent index and the latest-alert scan uses its ordering. Startup creates the index in place and does not recreate or clear either table.

Before adding demonstration alerts, back up `netpulse.db`. The Hands-on 7 seed command is repeatable and inserts only missing `[DEMO-H7]` messages:

```bash
python -m examples.seed_hands_on_7_alerts
python -m examples.seed_hands_on_7_alerts --cleanup
```

The cleanup command deletes only rows with the `[DEMO-H7]` marker; it leaves device rows and historical alerts untouched. The seed requires existing `Runtime Trace Router`, `Chennai-Edge-Router`, and `Sensor` devices.

## Consolidated Screenshots

The renamed H6, H7, and H8 screenshots are grouped in [`NetPulse-Screenshots/index.html`](NetPulse-Screenshots/index.html). The evidence gallery is maintained in this single folder; the source archive does not include local databases or dependencies.

## Request IDs and Logs

Each HTTP response includes `X-Request-ID`. A caller may provide a 1-64 character value containing only letters, numbers, underscores, or hyphens; otherwise NetPulse generates a UUID hex value. `request_id` correlates events from one HTTP request. `device_id` identifies a persisted device and may appear in multiple requests.

Application events are one JSON object per line. A status transition can produce records like:

```json
{"device_id":"d2b8d6f0-75d8-4dd3-a63b-c5dcd8138dd0","previous_status":"online","status":"offline","event":"device_status_changed","request_id":"lab-trace-401","level":"info","logger":"app.services.device_service","timestamp":"2026-11-30T10:20:50.395978Z"}
{"device_id":"d2b8d6f0-75d8-4dd3-a63b-c5dcd8138dd0","event":"offline_alert_created","request_id":"lab-trace-401","level":"info","logger":"app.services.device_service","timestamp":"2026-11-30T10:20:50.396271Z"}
{"request_id":"lab-trace-401","method":"PATCH","path":"/devices/{device_id}/status","status_code":200,"duration_ms":33.27,"event":"request_completed","level":"info","logger":"app.main","timestamp":"2026-11-30T10:20:50.424962Z"}
```

In this runtime check, device `d2b8d6f0-75d8-4dd3-a63b-c5dcd8138dd0` moved from online to offline under `lab-trace-401`, and the response returned the same request ID. The persisted alert count increased from two to three. Repeating the offline update with `lab-trace-402` left the count at three.

`INFO` records successful registration and status workflows plus every completed request. `WARNING` records handled 404 and 409 domain errors. `ERROR` records unexpected exceptions with their type and traceback; the HTTP error response does not expose exception details.

The redaction processor masks top-level fields named `password`, `token`, `api_key`, `authorization`, or `secret`, regardless of case. This is a last-resort safety net, not permission to log secrets. Do not log whole request bodies, credentials, connection URLs, personal data, or nested sensitive structures.

## ASGI and WSGI

FastAPI and Uvicorn serve the API through ASGI. Persistence currently uses synchronous SQLAlchemy sessions and repositories. FastAPI runs synchronous `def` route handlers in its worker thread pool, which keeps blocking database calls off the event loop; avoid adding synchronous database work directly to `async def` handlers. This keeps the current repository and transaction model simple, while an async SQLAlchemy migration may be useful if database concurrency becomes a bottleneck.

## Test

```bash
python -m pytest -q
```
