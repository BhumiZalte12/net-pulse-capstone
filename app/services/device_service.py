from uuid import UUID, uuid4

from app.events import (
    DeviceCreated,
    DeviceDeleted,
    EventBus,
    create_offline_alert,
)
from app.models import (
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummaryResponse,
    DeviceType,
    StatusUpdate,
)
from app.repositories.contracts import DeviceRepository


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository
        self.event_bus = EventBus()

    def register(self, device: DeviceCreate | DeviceResponse) -> DeviceResponse:
        if isinstance(device, DeviceResponse):
            registered_device = device
        else:
            registered_device = DeviceResponse(
                device_id=uuid4(), **device.model_dump()
            )

        if self.repository.get_device(registered_device.device_id) is not None:
            raise DeviceAlreadyExistsError(
                f"Device {registered_device.device_id} already exists"
            )

        registered_device = self.repository.add_device(registered_device)
        self.event_bus.publish(DeviceCreated(device_id=registered_device.device_id))
        return registered_device

    def list(self) -> list[DeviceResponse]:
        return self.repository.list_devices()

    def get_device_summary(self) -> DeviceSummaryResponse:
        devices = self.repository.list_devices()
        status_counts: dict[DeviceStatus, int] = {"online": 0, "offline": 0}
        device_types: set[DeviceType] = set()

        for device in devices:
            status_counts[device.status] += 1
            device_types.add(device.device_type)

        return DeviceSummaryResponse(
            total_devices=len(devices),
            online_count=status_counts["online"],
            offline_count=status_counts["offline"],
            device_types=sorted(device_types),
        )

    def get_device(self, device_id: UUID) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")
        return device

    def get(self, device_id: UUID) -> DeviceResponse:
        return self.get_device(device_id)

    def update_status(
        self, device_id: UUID, status: DeviceStatus | StatusUpdate
    ) -> DeviceResponse:
        current_device = self.repository.get_device(device_id)
        if current_device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")

        new_status = status.status if isinstance(status, StatusUpdate) else status
        updated_device = self.repository.update_status(device_id, new_status)
        if updated_device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")

        if current_device.status == "online" and updated_device.status == "offline":
            create_offline_alert(self.repository, device_id)

        return updated_device

    def delete(self, device_id: UUID) -> None:
        device = self.repository.delete_device(device_id)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")
        self.event_bus.publish(DeviceDeleted(device_id=device_id))
