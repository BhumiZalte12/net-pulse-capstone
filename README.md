 is showing failed to load page# Device API - NetPulse Capstone Hands-on 5

A FastAPI + React application for managing and monitoring network devices. This is the NetPulse capstone project combining advanced FastAPI list functionality with a React dashboard.

A small FastAPI modular monolith with route, service, repository, and event responsibilities. Device records and alerts are stored in SQLite at `netpulse.db` and persist across server restarts.

## Features

- ✅ **Advanced FastAPI Filtering**: GET /devices supports optional `status`, `device_type`, `search`, `limit`, `offset` parameters with proper validation
- ✅ **15 Demo Devices**: Idempotent seed script populates database with realistic network devices (routers, switches, servers)
- ✅ **React Dashboard**: Real-time device inventory display with summary cards and device table
- ✅ **CORS Support**: Frontend and backend run on separate ports with full cross-origin support
- ✅ **Python 3.9+ Compatible**: Fixed all union type hints for Python 3.9 compatibility

## Project Structure

```
net-pulse-capstone/
├── app/                        # FastAPI backend
│   ├── main.py                # FastAPI app with CORS middleware
│   ├── routes/
│   │   ├── devices.py         # Device endpoints with filtering
│   │   ├── alerts.py
│   │   └── health.py
│   ├── services/
│   │   ├── device_service.py  # Business logic
│   │   └── probe.py
│   ├── repositories/
│   │   ├── sqlalchemy_device_repository.py
│   │   └── device_repository.py
│   ├── db/
│   │   ├── database.py        # SQLite connection
│   │   └── models.py          # SQLAlchemy models
│   └── dependencies.py
├── frontend/                   # React dashboard
│   ├── index.html             # React component with Babel
│   ├── package.json
│   ├── vite.config.js
│   ├── tsconfig.json
│   └── server.py              # Simple HTTP server
├── scripts/
│   └── seed_devices.py        # Idempotent device seeder
├── tests/                     # pytest test suite
├── netpulse.db               # SQLite database (auto-created)
└── requirements.txt
```

## Run NetPulse

### Backend

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Seed database with 15 demo devices
python3 scripts/seed_devices.py

# Run tests
python3 -m pytest -q

# Start API server
python3 -m uvicorn app.main:app --reload
```

API documentation is available at `http://127.0.0.1:8000/docs`.

### Frontend

```bash
# Terminal 2
cd frontend
python3 -m http.server 5173
```

Open http://localhost:5173/ in your browser.

## API Endpoints

### Device Management

- `POST /devices` - Create a new device
- `GET /devices` - List devices with optional filtering:
  - `?status=online` or `?status=offline` - Filter by status
  - `?device_type=router|switch|server` - Filter by type
  - `?search=Cisco` - Search by device name
  - `?limit=10&offset=0` - Pagination (default limit: 10)
  - Invalid limit (0, >100) or offset (<0) return HTTP 422
- `GET /devices/{device_id}` - Get a specific device
- `PATCH /devices/{device_id}/status` - Update device status
- `GET /devices/{device_id}/probe` - Probe device reachability
- `GET /devices/summary` - Get device counts

### Alerts

- `GET /alerts` - List all alerts
- `GET /alerts?device_id={device_id}` - Get alerts for a specific device

### Health

- `GET /health` - Health check endpoint

## Seed Dataset

The seed script (`scripts/seed_devices.py`) creates 15 demo devices:

| Device Name | Type | IP Address | Status |
|---|---|---|---|
| Cisco-Core-Router-01 | router | 192.168.60.11 | online |
| Branch-Router-02 | router | 192.168.60.12 | offline |
| Office-Router-03 | router | 192.168.60.13 | online |
| Edge-Router-04 | router | 192.168.60.14 | online |
| Lab-Router-05 | router | 192.168.60.15 | offline |
| Cisco-Edge-Switch-01 | switch | 10.20.60.21 | online |
| Floor-Switch-02 | switch | 10.20.60.22 | online |
| Branch-Switch-03 | switch | 10.20.60.23 | offline |
| Lab-Switch-04 | switch | 10.20.60.24 | online |
| Access-Switch-05 | switch | 10.20.60.25 | online |
| App-Server-01 | server | 172.16.60.31 | online |
| Database-Server-02 | server | 172.16.60.32 | online |
| Backup-Server-03 | server | 172.16.60.33 | offline |
| File-Server-04 | server | 172.16.60.34 | online |
| Monitoring-Server-05 | server | 172.16.60.35 | online |

**Idempotent Seeding**: Running the seed script multiple times is safe. It identifies existing records by name and IP address and skips duplicates.

```bash
# First run
$ python3 scripts/seed_devices.py
Seed completed: 15 inserted, 0 skipped

# Second run (safe to repeat)
$ python3 scripts/seed_devices.py
Seed completed: 0 inserted, 15 skipped
```

## React Dashboard

The dashboard displays:

1. **Summary Cards**
   - Total Devices (all records)
   - Online Devices (status = "online")
   - Offline Devices (status = "offline")

2. **Device Inventory Table**
   - Device ID (UUID truncated)
   - Device Name
   - Device Type (router, switch, server)
   - IP Address
   - Status badge (green for online, red for offline)

3. **Features**
   - Real-time data fetching from FastAPI backend
   - Responsive design (mobile and desktop)
   - Loading and error states
   - Automatic data refresh on page load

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
python3 -m pytest -q
```

Expected: 32 tests pass.
