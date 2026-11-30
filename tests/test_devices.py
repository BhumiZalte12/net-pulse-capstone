from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.db.database import Base
from app.events import DeviceCreated, EventBus
from app.main import create_app
from app.services.device_service import DeviceAlreadyExistsError, DeviceService


@pytest.fixture
def client(tmp_path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'api-test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=test_engine)
    test_session_factory = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    monkeypatch.setattr(database, "SessionLocal", test_session_factory)

    app = create_app(database_engine=test_engine)
    with TestClient(app) as test_client:
        yield test_client
    test_engine.dispose()


def test_device_lifecycle_and_events(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    published_events: list[object] = []
    monkeypatch.setattr(
        EventBus, "publish", lambda _event_bus, event: published_events.append(event)
    )

    created = client.post(
        "/devices",
        json={
            "name": "Sensor",
            "device_type": "server",
            "ip_address": "192.168.1.10",
        },
    )
    assert created.status_code == 201
    device = created.json()

    assert client.get("/devices").json() == [device]
    assert device["status"] == "online"
    assert client.get(f"/devices/{device['device_id']}").json() == device
    assert isinstance(published_events[0], DeviceCreated)
    assert str(published_events[0].device_id) == device["device_id"]


def test_device_summary_returns_counts_and_sorted_unique_types(
    client: TestClient,
) -> None:
    client.post(
        "/devices",
        json={"name": "Router", "device_type": "router", "ip_address": "192.168.1.1"},
    )
    client.post(
        "/devices",
        json={
            "name": "Switch",
            "device_type": "switch",
            "ip_address": "192.168.1.2",
            "status": "offline",
        },
    )
    client.post(
        "/devices",
        json={"name": "Server", "device_type": "server", "ip_address": "192.168.1.3"},
    )

    response = client.get("/devices/summary")

    assert response.status_code == 200
    assert response.json() == {
        "total_devices": 3,
        "online_count": 2,
        "offline_count": 1,
        "device_types": ["router", "server", "switch"],
    }


def test_probe_is_simulated_and_does_not_change_device_or_alerts(
    client: TestClient,
) -> None:
    created = client.post(
        "/devices",
        json={
            "name": "Sensor",
            "device_type": "server",
            "ip_address": "192.168.1.10",
        },
    )
    device_id = created.json()["device_id"]
    alerts_before = client.get("/alerts").json()

    response = client.get(f"/devices/{device_id}/probe")

    assert response.status_code == 200
    assert response.json() == {
        "device_id": device_id,
        "reachable": True,
        "simulated": True,
    }
    assert client.get(f"/devices/{device_id}").json()["status"] == "online"
    assert client.get("/alerts").json() == alerts_before


def test_probe_returns_404_for_missing_device(client: TestClient) -> None:
    response = client.get(
        "/devices/00000000-0000-0000-0000-000000000001/probe"
    )

    assert response.status_code == 404


def test_repeated_offline_updates_persist_only_one_alert(
    client: TestClient,
) -> None:
    created = client.post(
        "/devices",
        json={
            "name": "Alert Router",
            "device_type": "router",
            "ip_address": "192.168.1.40",
        },
    )
    device_id = created.json()["device_id"]

    for _ in range(2):
        updated = client.patch(
            f"/devices/{device_id}/status", json={"status": "offline"}
        )
        assert updated.status_code == 200
        assert updated.json()["status"] == "offline"

    alerts = client.get("/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["device_id"] == device_id


def test_missing_device_returns_404(client: TestClient) -> None:
    response = client.get("/devices/00000000-0000-0000-0000-000000000001")

    assert response.status_code == 404
    assert response.json() == {"detail": "Device 00000000-0000-0000-0000-000000000001 not found"}


def test_duplicate_device_error_returns_409(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def raise_duplicate(_service: DeviceService, payload: object) -> None:
        raise DeviceAlreadyExistsError("Device already exists")

    monkeypatch.setattr(DeviceService, "register", raise_duplicate)
    response = client.post(
        "/devices",
        json={
            "name": "Sensor",
            "device_type": "server",
            "ip_address": "192.168.1.10",
        },
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Device already exists"}


def test_invalid_device_payload_returns_422(client: TestClient) -> None:
    response = client.post(
        "/devices",
        json={
            "name": "Sensor",
            "device_type": "router",
            "ip_address": "not-an-ip",
        },
    )

    assert response.status_code == 422
