from datetime import timezone

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import (
    DeviceAlertAnalytics,
    DeviceAnalyticsResponse,
    DeviceType,
    DeviceTypeAnalytics,
    LatestAlertAnalytics,
)

DEVICE_TYPES: tuple[DeviceType, ...] = ("router", "switch", "server")


class SQLAlchemyAnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    @staticmethod
    def _normalized_timestamp(timestamp):
        if timestamp.tzinfo is None:
            return timestamp.replace(tzinfo=timezone.utc)
        return timestamp

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        summary = self.session.execute(
            select(
                func.count(DeviceRow.device_id),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "online", 1), else_=0)), 0
                ),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "offline", 1), else_=0)), 0
                ),
            )
        ).one()
        total_alerts = self.session.scalar(select(func.count(AlertRow.id))) or 0

        valid_device = and_(
            DeviceRow.device_type.in_(DEVICE_TYPES),
            or_(DeviceRow.status == "online", DeviceRow.status == "offline"),
        )
        type_rows = self.session.execute(
            select(
                DeviceRow.device_type,
                func.count(DeviceRow.device_id),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "online", 1), else_=0)), 0
                ),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "offline", 1), else_=0)), 0
                ),
            )
            .where(valid_device)
            .group_by(DeviceRow.device_type)
            .order_by(DeviceRow.device_type)
        ).all()
        grouped_types = {
            row[0]: DeviceTypeAnalytics(
                device_type=row[0],
                total_count=row[1],
                online_count=row[2],
                offline_count=row[3],
            )
            for row in type_rows
        }
        device_type_counts = [
            grouped_types.get(
                device_type,
                DeviceTypeAnalytics(
                    device_type=device_type,
                    total_count=0,
                    online_count=0,
                    offline_count=0,
                ),
            )
            for device_type in DEVICE_TYPES
        ]

        alert_count = func.count(AlertRow.id)
        device_count_rows = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
                alert_count,
            )
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .where(valid_device)
            .group_by(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
            )
            .order_by(DeviceRow.name, DeviceRow.device_id)
        ).all()

        ranked_alerts = (
            select(
                AlertRow.id.label("alert_id"),
                func.row_number()
                .over(
                    partition_by=AlertRow.device_id,
                    order_by=(AlertRow.timestamp.desc(), AlertRow.id.desc()),
                )
                .label("alert_rank"),
            )
            .subquery()
        )
        latest_rows = self.session.execute(
            select(
                AlertRow.id,
                AlertRow.device_id,
                DeviceRow.name,
                AlertRow.message,
                AlertRow.timestamp,
            )
            .join(ranked_alerts, ranked_alerts.c.alert_id == AlertRow.id)
            .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .where(ranked_alerts.c.alert_rank == 1)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
        ).all()
        latest_alerts = [
            LatestAlertAnalytics(
                alert_id=row[0],
                device_id=row[1],
                device_name=row[2],
                message=row[3],
                timestamp=self._normalized_timestamp(row[4]),
            )
            for row in latest_rows
        ]
        latest_by_device = {alert.device_id: alert for alert in latest_alerts}

        device_alert_counts = [
            DeviceAlertAnalytics(
                device_id=row[0],
                device_name=row[1],
                device_type=row[2],
                status=row[3],
                alert_count=row[4],
                latest_alert=latest_by_device.get(row[0]),
            )
            for row in device_count_rows
        ]

        repeated_rows = self.session.execute(
            select(DeviceRow.device_id)
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .where(valid_device)
            .group_by(DeviceRow.device_id)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.name)
        ).all()
        device_counts_by_id = {
            device.device_id: device for device in device_alert_counts
        }
        repeated_alert_devices = [
            device_counts_by_id[row[0]]
            for row in repeated_rows
            if row[0] in device_counts_by_id
        ]

        return DeviceAnalyticsResponse(
            total_devices=summary[0],
            online_devices=summary[1],
            offline_devices=summary[2],
            total_alerts=total_alerts or 0,
            device_type_counts=device_type_counts,
            device_alert_counts=device_alert_counts,
            repeated_alert_device_count=len(repeated_alert_devices),
            repeated_alert_devices=repeated_alert_devices,
            latest_alerts=latest_alerts,
        )