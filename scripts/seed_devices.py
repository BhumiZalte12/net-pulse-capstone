"""
Seed script to populate NetPulse database with 15 demo devices.
Idempotent: identifies existing records by name and IP address, skips duplicates.
"""

from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow
from app.models import DeviceResponse
from app.services.device_service import DeviceService
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository

SEED_DEVICES = [
    {"name": "Cisco-Core-Router-01", "device_type": "router", "ip_address": "192.168.60.11", "status": "online"},
    {"name": "Branch-Router-02", "device_type": "router", "ip_address": "192.168.60.12", "status": "offline"},
    {"name": "Office-Router-03", "device_type": "router", "ip_address": "192.168.60.13", "status": "online"},
    {"name": "Edge-Router-04", "device_type": "router", "ip_address": "192.168.60.14", "status": "online"},
    {"name": "Lab-Router-05", "device_type": "router", "ip_address": "192.168.60.15", "status": "offline"},
    {"name": "Cisco-Edge-Switch-01", "device_type": "switch", "ip_address": "10.20.60.21", "status": "online"},
    {"name": "Floor-Switch-02", "device_type": "switch", "ip_address": "10.20.60.22", "status": "online"},
    {"name": "Branch-Switch-03", "device_type": "switch", "ip_address": "10.20.60.23", "status": "offline"},
    {"name": "Lab-Switch-04", "device_type": "switch", "ip_address": "10.20.60.24", "status": "online"},
    {"name": "Access-Switch-05", "device_type": "switch", "ip_address": "10.20.60.25", "status": "online"},
    {"name": "App-Server-01", "device_type": "server", "ip_address": "172.16.60.31", "status": "online"},
    {"name": "Database-Server-02", "device_type": "server", "ip_address": "172.16.60.32", "status": "online"},
    {"name": "Backup-Server-03", "device_type": "server", "ip_address": "172.16.60.33", "status": "offline"},
    {"name": "File-Server-04", "device_type": "server", "ip_address": "172.16.60.34", "status": "online"},
    {"name": "Monitoring-Server-05", "device_type": "server", "ip_address": "172.16.60.35", "status": "online"},
]


def seed_devices():
    """
    Seed the database with demo devices.
    Idempotent: skips devices that already exist by name and IP address.
    """
    engine = create_engine("sqlite:///./netpulse.db", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = SessionLocal()
    
    try:
        inserted_count = 0
        skipped_count = 0
        
        for device_data in SEED_DEVICES:
            existing = session.scalar(
                select(DeviceRow).where(
                    (DeviceRow.name == device_data["name"]) |
                    (DeviceRow.ip_address == device_data["ip_address"])
                )
            )
            
            if existing is not None:
                skipped_count += 1
                continue
            
            new_device = DeviceRow(
                device_id=uuid4(),
                name=device_data["name"],
                device_type=device_data["device_type"],
                ip_address=device_data["ip_address"],
                status=device_data["status"],
            )
            session.add(new_device)
            inserted_count += 1
        
        session.commit()
        print(f"Seed completed: {inserted_count} inserted, {skipped_count} skipped")
        
    except Exception as e:
        session.rollback()
        print(f"Error during seeding: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed_devices()
