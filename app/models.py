"""
app/models.py – SQLAlchemy ORM models for LANWatch.
"""
from datetime import datetime, timezone
from typing import Optional

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


# ── Helpers ───────────────────────────────────────────────────────────────────

def utcnow() -> datetime:
    """Return a naive UTC timestamp compatible with SQLite (no tzinfo).

    SQLite's DateTime column stores and returns naive datetimes, so all
    comparisons and arithmetic must use naive datetimes to avoid
    'can't subtract offset-naive and offset-aware' TypeErrors.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ── User ──────────────────────────────────────────────────────────────────────

class User(UserMixin, db.Model):
    """Application user with hashed password and optional admin role."""

    __tablename__ = "users"

    id: int = db.Column(db.Integer, primary_key=True)
    username: str = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email: str = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash: str = db.Column(db.String(256), nullable=False)
    is_admin: bool = db.Column(db.Boolean, default=False, nullable=False)
    created_at: datetime = db.Column(db.DateTime, default=utcnow, nullable=False)

    # Consent (user confirms they are authorized to scan)
    consent_given: bool = db.Column(db.Boolean, default=False, nullable=False)
    consent_at: Optional[datetime] = db.Column(db.DateTime, nullable=True)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User {self.username}>"


# ── Device ────────────────────────────────────────────────────────────────────

class TrustStatus:
    UNKNOWN = "unknown"
    TRUSTED = "trusted"
    UNTRUSTED = "untrusted"


class DeviceStatus:
    ONLINE = "online"
    OFFLINE = "offline"


class Device(db.Model):
    """Represents a network device discovered via ARP scan."""

    __tablename__ = "devices"

    id: int = db.Column(db.Integer, primary_key=True)
    mac: str = db.Column(db.String(17), unique=True, nullable=False, index=True)
    ip: str = db.Column(db.String(45), nullable=False)
    hostname: Optional[str] = db.Column(db.String(255), nullable=True)
    vendor: Optional[str] = db.Column(db.String(255), nullable=True)
    device_type: Optional[str] = db.Column(db.String(64), nullable=True)
    trust_status: str = db.Column(
        db.String(16), default=TrustStatus.UNKNOWN, nullable=False
    )
    status: str = db.Column(
        db.String(16), default=DeviceStatus.OFFLINE, nullable=False
    )
    first_seen: datetime = db.Column(db.DateTime, default=utcnow, nullable=False)
    last_seen: datetime = db.Column(db.DateTime, default=utcnow, nullable=False)
    name: Optional[str] = db.Column(db.String(128), nullable=True)
    notes: Optional[str] = db.Column(db.Text, nullable=True)

    # Relationships
    scan_results = db.relationship(
        "ScanResult", back_populates="device", cascade="all, delete-orphan"
    )
    alerts = db.relationship(
        "Alert", back_populates="device", cascade="all, delete-orphan"
    )
    events = db.relationship(
        "DeviceEvent", back_populates="device", cascade="all, delete-orphan",
        order_by="DeviceEvent.timestamp"
    )

    @property
    def display_name(self) -> str:
        return self.name or self.hostname or self.ip

    def __repr__(self) -> str:
        return f"<Device {self.mac} {self.ip}>"


# ── Scan ──────────────────────────────────────────────────────────────────────

class ScanStatus:
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Scan(db.Model):
    """A single network scan session."""

    __tablename__ = "scans"

    id: int = db.Column(db.Integer, primary_key=True)
    started_at: datetime = db.Column(db.DateTime, default=utcnow, nullable=False)
    finished_at: Optional[datetime] = db.Column(db.DateTime, nullable=True)
    subnet: str = db.Column(db.String(32), nullable=False)
    devices_found: int = db.Column(db.Integer, default=0, nullable=False)
    new_devices: int = db.Column(db.Integer, default=0, nullable=False)
    status: str = db.Column(
        db.String(16), default=ScanStatus.RUNNING, nullable=False
    )
    error_message: Optional[str] = db.Column(db.Text, nullable=True)

    results = db.relationship(
        "ScanResult", back_populates="scan", cascade="all, delete-orphan"
    )

    @property
    def duration_seconds(self) -> Optional[float]:
        if self.finished_at and self.started_at:
            return (self.finished_at - self.started_at).total_seconds()
        return None

    def __repr__(self) -> str:
        return f"<Scan {self.id} {self.subnet} {self.status}>"


# ── ScanResult ────────────────────────────────────────────────────────────────

class ScanResult(db.Model):
    """One device entry within a scan."""

    __tablename__ = "scan_results"

    id: int = db.Column(db.Integer, primary_key=True)
    scan_id: int = db.Column(
        db.Integer, db.ForeignKey("scans.id"), nullable=False, index=True
    )
    device_id: int = db.Column(
        db.Integer, db.ForeignKey("devices.id"), nullable=False, index=True
    )
    ip: str = db.Column(db.String(45), nullable=False)
    is_online: bool = db.Column(db.Boolean, default=True, nullable=False)

    scan = db.relationship("Scan", back_populates="results")
    device = db.relationship("Device", back_populates="scan_results")


# ── Alert ─────────────────────────────────────────────────────────────────────

class AlertType:
    NEW_DEVICE = "new_device"
    UNTRUSTED = "untrusted"
    DEVICE_RETURNED = "device_returned"
    IP_CHANGED = "ip_changed"
    DEVICE_OFFLINE = "device_offline"


class AlertSeverity:
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Alert(db.Model):
    """Alert generated by scan change detection."""

    __tablename__ = "alerts"

    id: int = db.Column(db.Integer, primary_key=True)
    device_id: Optional[int] = db.Column(
        db.Integer, db.ForeignKey("devices.id"), nullable=True, index=True
    )
    type: str = db.Column(db.String(32), nullable=False)
    message: str = db.Column(db.Text, nullable=False)
    severity: str = db.Column(
        db.String(16), default=AlertSeverity.INFO, nullable=False
    )
    created_at: datetime = db.Column(db.DateTime, default=utcnow, nullable=False)
    is_read: bool = db.Column(db.Boolean, default=False, nullable=False)
    is_resolved: bool = db.Column(db.Boolean, default=False, nullable=False)

    device = db.relationship("Device", back_populates="alerts")

    def __repr__(self) -> str:
        return f"<Alert {self.type} device={self.device_id}>"


# ── DeviceEvent ───────────────────────────────────────────────────────────────

class EventType:
    FIRST_SEEN = "first_seen"
    CAME_ONLINE = "came_online"
    WENT_OFFLINE = "went_offline"
    IP_CHANGED = "ip_changed"
    TRUST_CHANGED = "trust_changed"
    NAME_CHANGED = "name_changed"


class DeviceEvent(db.Model):
    """Timeline event for a device (activity log)."""

    __tablename__ = "device_events"

    id: int = db.Column(db.Integer, primary_key=True)
    device_id: int = db.Column(
        db.Integer, db.ForeignKey("devices.id"), nullable=False, index=True
    )
    event_type: str = db.Column(db.String(32), nullable=False)
    description: str = db.Column(db.Text, nullable=False)
    timestamp: datetime = db.Column(db.DateTime, default=utcnow, nullable=False)

    device = db.relationship("Device", back_populates="events")

    def __repr__(self) -> str:
        return f"<DeviceEvent {self.event_type} device={self.device_id}>"
