from app.models import DeviceAnalyticsResponse
from app.repositories.contracts import AnalyticsRepository


class AnalyticsService:
    def __init__(self, repository: AnalyticsRepository) -> None:
        self.repository = repository

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        return self.repository.get_device_analytics()