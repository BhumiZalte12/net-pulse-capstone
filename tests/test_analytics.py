from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import Base, get_session
from app.db.models import AlertRow, DeviceRow
from app.main import create_app


@pytest.fixture
def analytics_client(tmp_path) -> Generator[tuple[TestClient, sessionmaker], None, None]:
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'analytics-test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=test_engine)
    test_session_factory = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    def override_get_session() -> Generator[Session, None, None]:
        session = test_session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app = create_app(database_engine=test_engine)
    app.dependency_overrides[get_session] = override_get_session
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            yield client, test_session_factory
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def test_analytics_groups_joins_finds_repeats_and_orders_latest_alerts(
    analytics_client,
) -> None:
    client, session_factory = analytics_client
    router_id, switch_id, server_id = uuid4(), uuid4(), uuid4()
    now = datetime.now(timezone.utc)
    with session_factory() as session:
        session.add_all(
            [
                DeviceRow(
                    device_id=router_id,
                    name="Analytics Router",
                    device_type="router",
                    ip_address="192.0.2.10",
                    status="online",
                ),
                DeviceRow(
                    device_id=switch_id,
                    name="Analytics Switch",
                    device_type="switch",
                    ip_address="192.0.2.11",
                    status="offline",
                ),
                DeviceRow(
                    device_id=server_id,
                    name="Analytics Server",
                    device_type="server",
                    ip_address="192.0.2.12",
                    status="online",
                ),
            ]
        )
        session.add_all(
            [
                AlertRow(
                    device_id=router_id,
                    message="Router alert one",
                    timestamp=now,
                ),
                AlertRow(
                    device_id=router_id,
                    message="Router alert two",
                    timestamp=now + timedelta(seconds=2),
                ),
                AlertRow(
                    device_id=server_id,
                    message="Server alert",
                    timestamp=now + timedelta(seconds=1),
                ),
            ]
        )
        session.commit()

    response = client.get(
        "/analytics/devices", headers={"X-Request-ID": "analytics-test-1"}
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "analytics-test-1"
    result = response.json()
    assert result["total_devices"] == 3
    assert result["online_devices"] == 2
    assert result["offline_devices"] == 1
    assert result["total_alerts"] == 3
    assert result["device_type_counts"] == [
        {"device_type": "router", "total_count": 1, "online_count": 1, "offline_count": 0},
        {"device_type": "switch", "total_count": 1, "online_count": 0, "offline_count": 1},
        {"device_type": "server", "total_count": 1, "online_count": 1, "offline_count": 0},
    ]
    counts = {device["device_name"]: device for device in result["device_alert_counts"]}
    assert counts["Analytics Router"]["alert_count"] == 2
    assert counts["Analytics Switch"]["alert_count"] == 0
    assert counts["Analytics Switch"]["latest_alert"] is None
    assert result["repeated_alert_device_count"] == 1
    assert result["repeated_alert_devices"][0]["device_name"] == "Analytics Router"
    assert result["repeated_alert_devices"][0]["latest_alert"]["message"] == "Router alert two"
    assert [alert["message"] for alert in result["latest_alerts"]] == [
        "Router alert two",
        "Server alert",
    ]


def test_analytics_returns_zero_counts_for_empty_database(analytics_client) -> None:
    client, _ = analytics_client

    response = client.get("/analytics/devices")

    assert response.status_code == 200
    assert response.json() == {
        "total_devices": 0,
        "online_devices": 0,
        "offline_devices": 0,
        "total_alerts": 0,
        "device_type_counts": [
            {"device_type": "router", "total_count": 0, "online_count": 0, "offline_count": 0},
            {"device_type": "switch", "total_count": 0, "online_count": 0, "offline_count": 0},
            {"device_type": "server", "total_count": 0, "online_count": 0, "offline_count": 0},
        ],
        "device_alert_counts": [],
        "repeated_alert_device_count": 0,
        "repeated_alert_devices": [],
        "latest_alerts": [],
    }