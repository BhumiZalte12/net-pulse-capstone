from typing import Dict, Optional, Union
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status, HTTPException
import structlog

from app.dependencies import get_device_service
from app.models import (
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummaryResponse,
    DeviceType,
    StatusUpdate,
)
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter(prefix="/devices", tags=["devices"])
logger = structlog.get_logger(__name__)

DEFAULT_PAGE_SIZE = 10


@router.post(
    "",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "A device with this ID already exists."}},
)
def create_device(
    payload: DeviceCreate,
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceResponse:
    logger.info("device_registration_requested")
    return service.register(payload)


@router.get("", response_model=list[DeviceResponse])
def list_devices(
    search: Optional[str] = Query(default=None, description="Match device name or IP address"),
    status_filter: Optional[DeviceStatus] = Query(default=None, alias="status"),
    device_type: Optional[DeviceType] = Query(default=None),
    limit: Optional[int] = Query(default=None),
    offset: int = Query(default=0),
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> list[DeviceResponse]:
    if limit is not None and (limit <= 0 or limit > 100):
        raise HTTPException(status_code=422, detail="Invalid limit: must be between 1 and 100")

    if offset < 0:
        raise HTTPException(status_code=422, detail="Invalid offset: must be >= 0")

    devices = service.list(search=search, status=status_filter, device_type=device_type)
    if limit is None:
        if offset > 0:
            limit = DEFAULT_PAGE_SIZE
        else:
            return devices

    return devices[offset : offset + limit]


@router.get("/summary", response_model=DeviceSummaryResponse)
def get_device_summary(
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceSummaryResponse:
    return service.get_device_summary()


@router.get("/{device_id}/probe")
async def probe_device(
    device_id: UUID,
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> Dict[str, Union[str, bool]]:
    service.get_device(device_id)
    return await simulate_device_probe(str(device_id))


@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
)
def get_device(
    device_id: UUID,
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceResponse:
    return service.get_device(device_id)


@router.patch(
    "/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
)
def update_device_status(
    device_id: UUID,
    payload: StatusUpdate,
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceResponse:
    return service.update_status(device_id, payload)
