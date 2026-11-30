from fastapi.testclient import TestClient
import pytest

from app.events import DeviceCreated
from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def test_device_lifecycle_and_events(client: TestClient) -> None:
    published_events: list[object] = []
    client.app.state.device_service.event_bus.subscribe(published_events.append)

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

def test_missing_device_returns_404(client: TestClient) -> None:
    response = client.get("/devices/00000000-0000-0000-0000-000000000001")

    assert response.status_code == 404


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
