from fastapi import Depends

from app.db.database import Session, get_session
from app.repositories.contracts import AnalyticsRepository, DeviceRepository
from app.repositories.sqlalchemy_analytics_repository import (
    SQLAlchemyAnalyticsRepository,
)
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from app.services.analytics_service import AnalyticsService


def get_device_service(
    session: Session = Depends(get_session, scope="function"),
) -> DeviceService:
    repository: DeviceRepository = SQLAlchemyDeviceRepository(session)
    return DeviceService(repository)


def get_analytics_service(
    session: Session = Depends(get_session, scope="function"),
) -> AnalyticsService:
    repository: AnalyticsRepository = SQLAlchemyAnalyticsRepository(session)
    return AnalyticsService(repository)