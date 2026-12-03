"""
app/scanner/scan_service.py – orchestrates a full scan: discovery, DB updates,
change detection, alert creation.
"""
import logging
import threading
from datetime import datetime, timezone
from typing import Any, Optional

from flask import current_app

logger = logging.getLogger(__name__)

# Global scan state (single-scan-at-a-time model)
_scan_lock = threading.Lock()
_scan_state: dict[str, Any] = {
    "running": False,
    "progress": 0,
    "message": "Idle",
    "last_scan_id": None,
}


def get_scan_state() -> dict[str, Any]:
    return dict(_scan_state)


def _update_state(running: bool, progress: int, message: str) -> None:
    _scan_state["running"] = running
    _scan_state["progress"] = progress
    _scan_state["message"] = message


def _resolve_hostnames_batch(raw_devices: list[dict]) -> list[dict]:
    """Add 'hostname' key to each device dict (best-effort)."""
    from app.scanner.arp_scan import resolve_hostname

    for dev in raw_devices:
        dev["hostname"] = resolve_hostname(dev["ip"])
    return raw_devices


def _enrich_device(
    dev: dict, oui_csv: str
) -> dict:
    """Add vendor + device_type to a raw device dict."""
    from app.scanner.vendor_lookup import guess_device_type, lookup_vendor

    vendor = dev.get("vendor") or lookup_vendor(dev["mac"], oui_csv)
    hostname = dev.get("hostname")
    dev["vendor"] = vendor
    dev["device_type"] = guess_device_type(vendor, hostname)
    return dev


def _build_diff(
    current_macs: set[str],
    previous_macs: set[str],
    current_by_mac: dict[str, dict],
    previous_by_mac: dict[str, dict],
) -> dict[str, list[str]]:
    """Compare two scan result sets and return change categories."""
    new_macs = current_macs - previous_macs
    missing_macs = previous_macs - current_macs
    common_macs = current_macs & previous_macs

    ip_changed = [
        m
        for m in common_macs
        if current_by_mac[m]["ip"] != previous_by_mac[m]["ip"]
    ]
    return {
        "new": list(new_macs),
        "missing": list(missing_macs),
        "returned": [],  # populated by caller using device history
        "ip_changed": ip_changed,
    }


def run_scan(app, subnet: Optional[str] = None) -> Optional[int]:
    """
    Run a full network scan in the calling thread.
    Should be called from a background thread.
    Returns the Scan.id on completion, or None on failure.
    """
    with app.app_context():
        from app.extensions import db
        from app.models import (
            Alert,
            AlertSeverity,
            AlertType,
            Device,
            DeviceEvent,
            DeviceStatus,
            EventType,
            Scan,
            ScanResult,
            ScanStatus,
            TrustStatus,
            utcnow,
        )
        from app.scanner.network_utils import get_local_subnet, validate_subnet

        demo_mode: bool = app.config.get("DEMO_MODE", False)

        # Determine subnet
        if subnet is None:
            if demo_mode:
                from app.scanner.demo_mode import DEMO_SUBNET
                subnet = DEMO_SUBNET
            else:
                subnet = get_local_subnet()

        if not subnet:
            _update_state(False, 0, "Could not detect local subnet.")
            logger.error("Subnet detection failed.")
            return None

        # Validate subnet
        valid, err = validate_subnet(subnet)
        if not valid:
            _update_state(False, 0, f"Subnet rejected: {err}")
            logger.error("Subnet validation failed: %s", err)
            return None

        # Rate-limit: check last scan time
        last_scan = Scan.query.order_by(Scan.started_at.desc()).first()
        min_interval = app.config.get("SCAN_MIN_INTERVAL", 30)
        if last_scan and last_scan.finished_at:
            elapsed = (utcnow() - last_scan.finished_at).total_seconds()
            if elapsed < min_interval:
                msg = f"Rate limit: wait {int(min_interval - elapsed)}s before next scan."
                _update_state(False, 0, msg)
                logger.info(msg)
                return None

        # Create Scan record
        scan = Scan(subnet=subnet, status=ScanStatus.RUNNING)
        db.session.add(scan)
        db.session.commit()
        _update_state(True, 10, f"Scanning {subnet}…")
        _scan_state["last_scan_id"] = scan.id

        try:
            # ── Discovery phase ──────────────────────────────────────────
            _update_state(True, 20, "Sending ARP requests…")
            if demo_mode:
                from app.scanner.demo_mode import generate_demo_scan
                raw_devices = generate_demo_scan()
                method = "demo"
            else:
                from app.scanner.arp_scan import run_arp_scan
                raw_devices, method = run_arp_scan(
                    subnet,
                    timeout=app.config.get("SCAN_TIMEOUT", 3),
                    retries=app.config.get("SCAN_RETRIES", 1),
                )
            logger.info("Discovery via %s: %d devices found", method, len(raw_devices))

            # ── Hostname resolution ──────────────────────────────────────
            _update_state(True, 50, "Resolving hostnames…")
            if not demo_mode:
                raw_devices = _resolve_hostnames_batch(raw_devices)

            # ── Enrich with vendor/type ──────────────────────────────────
            _update_state(True, 65, "Looking up vendors…")
            oui_csv = app.config.get("OUI_CSV_PATH", "")
            for dev in raw_devices:
                _enrich_device(dev, oui_csv)

            # ── Previous scan for diff ───────────────────────────────────
            prev_scan = (
                Scan.query.filter(
                    Scan.id != scan.id,
                    Scan.status == ScanStatus.COMPLETED,
                )
                .order_by(Scan.started_at.desc())
                .first()
            )
            prev_macs: set[str] = set()
            prev_by_mac: dict[str, Any] = {}
            if prev_scan:
                for sr in prev_scan.results:
                    prev_macs.add(sr.device.mac)
                    prev_by_mac[sr.device.mac] = {"ip": sr.ip}

            # ── Update device inventory ──────────────────────────────────
            _update_state(True, 75, "Updating device inventory…")
            current_macs: set[str] = set()
            current_by_mac: dict[str, Any] = {}
            new_device_count = 0

            for dev_data in raw_devices:
                mac = dev_data["mac"].upper()
                ip = dev_data["ip"]
                current_macs.add(mac)
                current_by_mac[mac] = {"ip": ip}

                device = Device.query.filter_by(mac=mac).first()
                is_new = device is None

                if is_new:
                    device = Device(
                        mac=mac,
                        ip=ip,
                        hostname=dev_data.get("hostname"),
                        vendor=dev_data.get("vendor"),
                        device_type=dev_data.get("device_type"),
                        trust_status=TrustStatus.UNKNOWN,
                        status=DeviceStatus.ONLINE,
                    )
                    db.session.add(device)
                    db.session.flush()  # get device.id

                    # First-seen event
                    db.session.add(DeviceEvent(
                        device_id=device.id,
                        event_type=EventType.FIRST_SEEN,
                        description=f"First seen at {ip}",
                    ))
                    new_device_count += 1

                    # Alert: new device
                    db.session.add(Alert(
                        device_id=device.id,
                        type=AlertType.NEW_DEVICE,
                        message=f"New device discovered: {mac} at {ip} ({dev_data.get('vendor', 'Unknown vendor')})",
                        severity=AlertSeverity.WARNING,
                    ))
                else:
                    # IP change?
                    if device.ip != ip:
                        db.session.add(DeviceEvent(
                            device_id=device.id,
                            event_type=EventType.IP_CHANGED,
                            description=f"IP changed from {device.ip} to {ip}",
                        ))
                        db.session.add(Alert(
                            device_id=device.id,
                            type=AlertType.IP_CHANGED,
                            message=f"Device {mac} IP changed: {device.ip} → {ip}",
                            severity=AlertSeverity.INFO,
                        ))
                        device.ip = ip

                    # Came back online?
                    if device.status == DeviceStatus.OFFLINE:
                        db.session.add(DeviceEvent(
                            device_id=device.id,
                            event_type=EventType.CAME_ONLINE,
                            description=f"Device came back online at {ip}",
                        ))
                        db.session.add(Alert(
                            device_id=device.id,
                            type=AlertType.DEVICE_RETURNED,
                            message=f"Device {device.display_name} ({mac}) is back online.",
                            severity=AlertSeverity.INFO,
                        ))

                    # Update fields
                    device.ip = ip
                    device.hostname = device.hostname or dev_data.get("hostname")
                    device.vendor = device.vendor or dev_data.get("vendor")
                    device.device_type = device.device_type or dev_data.get("device_type")
                    device.status = DeviceStatus.ONLINE
                    device.last_seen = utcnow()

                # Alert: untrusted device seen
                if device.trust_status == TrustStatus.UNTRUSTED:
                    db.session.add(Alert(
                        device_id=device.id,
                        type=AlertType.UNTRUSTED,
                        message=f"Untrusted device active: {device.display_name} ({mac}) at {ip}",
                        severity=AlertSeverity.CRITICAL,
                    ))

                # Scan result
                db.session.add(ScanResult(
                    scan_id=scan.id,
                    device_id=device.id,
                    ip=ip,
                    is_online=True,
                ))

            # Mark devices NOT seen in this scan as offline
            all_devices = Device.query.all()
            for device in all_devices:
                if device.mac not in current_macs and device.status == DeviceStatus.ONLINE:
                    device.status = DeviceStatus.OFFLINE
                    db.session.add(DeviceEvent(
                        device_id=device.id,
                        event_type=EventType.WENT_OFFLINE,
                        description="Device no longer visible in scan.",
                    ))

            # Finalize scan record
            scan.finished_at = utcnow()
            scan.devices_found = len(raw_devices)
            scan.new_devices = new_device_count
            scan.status = ScanStatus.COMPLETED
            db.session.commit()

            _update_state(False, 100, f"Scan complete: {len(raw_devices)} devices found.")
            logger.info("Scan %d complete: %d devices, %d new.", scan.id, len(raw_devices), new_device_count)
            return scan.id

        except Exception as exc:
            logger.exception("Scan %d failed: %s", scan.id, exc)
            scan.status = ScanStatus.FAILED
            scan.error_message = str(exc)
            scan.finished_at = utcnow()
            try:
                db.session.commit()
            except Exception:
                db.session.rollback()
            _update_state(False, 0, f"Scan failed: {exc}")
            return None


def trigger_scan(app, subnet: Optional[str] = None) -> bool:
    """
    Launch a scan in a background thread if not already running.
    Returns True if scan was started, False if already running.
    """
    if not _scan_lock.acquire(blocking=False):
        return False
    try:
        if _scan_state["running"]:
            _scan_lock.release()
            return False
        _update_state(True, 5, "Starting scan…")

        def _worker():
            try:
                run_scan(app, subnet)
            finally:
                _scan_lock.release()

        t = threading.Thread(target=_worker, daemon=True)
        t.start()
        return True
    except Exception:
        _scan_lock.release()
        raise
