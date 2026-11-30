 is showing failed to load page# Device API

A small FastAPI modular monolith with route, service, repository, and event responsibilities. Device records and alerts are stored in SQLite at `netpulse.db` and persist across server restarts.

## Start

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

API documentation is available at `http://127.0.0.1:8000/docs`.

## ASGI and WSGI

FastAPI is the framework that defines this API. Uvicorn is the server that runs it using ASGI, the asynchronous Python web-server interface. WSGI is an older synchronous interface used by many traditional Python web apps; this FastAPI app is served as ASGI.

## Test

```bash
pytest
```
