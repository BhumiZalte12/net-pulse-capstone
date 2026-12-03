import argparse
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import AlertRow, DeviceRow

DEMO_ALERT_PREFIX = "[DEMO-H7]"
DEMO_ALERTS = (
    ("Runtime Trace Router", "[DEMO-H7] 01 packet loss threshold on monitoring uplink"),
    ("Runtime Trace Router", "[DEMO-H7] 02 link flap follow-up for interface xe-0/0/1"),
    ("Chennai-Edge-Router", "[DEMO-H7] 03 registration health check for edge router"),
    ("Sensor", "[DEMO-H7] 04 thermal telemetry review for sensor host"),
)


def seed_demo_alerts(session: Session) -> tuple[list[int], int]:
    target_names = {device_name for device_name, _ in DEMO_ALERTS}
    devices = {
        device.name: device
        for device in session.scalars(
            select(DeviceRow).where(DeviceRow.name.in_(target_names))
        ).all()
    }
    missing_names = target_names - devices.keys()
    if missing_names:
        raise ValueError(f"Missing demo target devices: {', '.join(sorted(missing_names))}")

    now = datetime.now(timezone.utc)
    alert_ids: list[int] = []
    inserted = 0
    for offset, (device_name, message) in enumerate(DEMO_ALERTS):
        device = devices[device_name]
        existing_id = session.scalar(
            select(AlertRow.id).where(
                AlertRow.device_id == device.device_id,
                AlertRow.message == message,
            )
        )
        if existing_id is not None:
            alert_ids.append(existing_id)
            continue

        alert = AlertRow(
            device_id=device.device_id,
            message=message,
            timestamp=now + timedelta(seconds=offset),
        )
        session.add(alert)
        session.flush()
        alert_ids.append(alert.id)
        inserted += 1

    return alert_ids, inserted


def cleanup_demo_alerts(session: Session) -> int:
    result = session.execute(
        delete(AlertRow).where(AlertRow.message.like(f"{DEMO_ALERT_PREFIX}%"))
    )
    return result.rowcount or 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed or remove Hands-on 7 demo alerts.")
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Remove only alerts whose messages start with [DEMO-H7].",
    )
    args = parser.parse_args()

    with SessionLocal.begin() as session:
        if args.cleanup:
            print(f"Removed demo alerts: {cleanup_demo_alerts(session)}")
            return
        alert_ids, inserted = seed_demo_alerts(session)

    print(f"Demo alert rows inserted: {inserted}")
    for alert_id, (_, message) in zip(alert_ids, DEMO_ALERTS, strict=True):
        print(f"alert_id={alert_id} {message}")


if __name__ == "__main__":
    main()