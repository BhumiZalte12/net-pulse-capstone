from uuid import UUID

from fastapi import APIRouter, Request, status

from app.models import (
    DeviceCreate,
    DeviceResponse,
    DeviceSummaryResponse,
    StatusUpdate,
)
from app.services.probe import simulate_device_probe
from app.services.device_service import DeviceService

router = APIRouter(prefix="/devices", tags=["devices"])


def _service(request: Request) -> DeviceService:
    return request.app.state.device_service


@router.post(
    "",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "A device with this ID already exists."}},
)
def create_device(payload: DeviceCreate, request: Request) -> DeviceResponse:
    return _service(request).register(payload)


@router.get("", response_model=list[DeviceResponse])
def list_devices(request: Request) -> list[DeviceResponse]:
    return _service(request).list()


@router.get("/summary", response_model=DeviceSummaryResponse)
def get_device_summary(request: Request) -> DeviceSummaryResponse:
    return _service(request).get_device_summary()


@router.get("/{device_id}/probe")
async def probe_device(device_id: UUID, request: Request) -> dict[str, str | bool]:
    _service(request).get_device(device_id)
    return await simulate_device_probe(str(device_id))


@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
)
def get_device(device_id: UUID, request: Request) -> DeviceResponse:
    return _service(request).get_device(device_id)


@router.patch(
    "/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
)
def update_device_status(
    device_id: UUID, payload: StatusUpdate, request: Request
) -> DeviceResponse:
    return _service(request).update_status(device_id, payload)


