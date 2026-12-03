from typing import Optional, Protocol
from uuid import UUID

from app.models import (
    AlertResponse,
    DeviceAnalyticsResponse,
    DeviceResponse,
    DeviceStatus,
)


class AnalyticsRepository(Protocol):
    def get_device_analytics(self) -> DeviceAnalyticsResponse: ...


class DeviceRepository(Protocol):
    def add_device(self, device: DeviceResponse) -> DeviceResponse: ...

    def list_devices(self) -> list[DeviceResponse]: ...

    def get_device(self, device_id: UUID) -> Optional[DeviceResponse]: ...

    def update_status(
        self, device_id: UUID, status: DeviceStatus
    ) -> Optional[DeviceResponse]: ...

    def save_alert(self, alert: AlertResponse) -> AlertResponse: ...

    def list_alerts(self, device_id: Optional[UUID] = None) -> list[AlertResponse]: ...

    def delete_device(self, device_id: UUID) -> Optional[DeviceResponse]: ...