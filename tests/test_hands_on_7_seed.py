from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from examples.seed_hands_on_7_alerts import (
    cleanup_demo_alerts,
    seed_demo_alerts,
)


def test_demo_alert_seed_is_idempotent_and_cleanup_preserves_history(tmp_path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'seed-test.db'}")
    Base.metadata.create_all(bind=engine)
    repeated_device_id = uuid4()
    with Session(engine) as session:
        session.add_all(
            [
                DeviceRow(
                    device_id=repeated_device_id,
                    name="Runtime Trace Router",
                    device_type="router",
                    ip_address="192.0.2.20",
                    status="offline",
                ),
                DeviceRow(
                    device_id=uuid4(),
                    name="Chennai-Edge-Router",
                    device_type="router",
                    ip_address="192.0.2.21",
                    status="online",
                ),
                DeviceRow(
                    device_id=uuid4(),
                    name="Sensor",
                    device_type="server",
                    ip_address="192.0.2.22",
                    status="online",
                ),
                AlertRow(
                    device_id=repeated_device_id,
                    message="Pre-existing alert must remain",
                    timestamp=datetime.now(timezone.utc),
                ),
            ]
        )
        session.commit()

        first_ids, first_inserted = seed_demo_alerts(session)
        session.commit()
        second_ids, second_inserted = seed_demo_alerts(session)
        session.commit()

        assert len(first_ids) == 4
        assert len(set(first_ids)) == 4
        assert first_inserted == 4
        assert second_ids == first_ids
        assert second_inserted == 0
        assert session.scalar(select(AlertRow).where(AlertRow.message == "Pre-existing alert must remain"))
        assert session.query(AlertRow).count() == 5

        assert cleanup_demo_alerts(session) == 4
        session.commit()
        remaining = session.scalars(select(AlertRow)).all()
        assert [alert.message for alert in remaining] == ["Pre-existing alert must remain"]

    engine.dispose()