"""
seed_demo.py – Populate the LANWatch database with realistic demo data.

Usage:
    python seed_demo.py

Runs 3 simulated scans, assigns trust statuses to devices, and ensures
all dashboard charts, the topology map, alerts, scan history and diff
pages have visible content for screenshots.
"""
import os

# Force demo mode + development config
os.environ.setdefault("LANWATCH_DEMO_MODE", "true")
os.environ.setdefault("FLASK_ENV", "development")
os.environ.setdefault("SECRET_KEY", "demo-seed-secret")

from dotenv import load_dotenv
load_dotenv()

from app import create_app
from app.extensions import db
from app.models import (
    Alert, AlertSeverity, AlertType,
    Device, DeviceEvent, DeviceStatus, EventType,
    Scan, ScanResult, ScanStatus,
    TrustStatus, User, utcnow,
)
from app.scanner.demo_mode import generate_demo_scan
from app.scanner.vendor_lookup import guess_device_type, lookup_vendor

app = create_app("development")

OUI_CSV = app.config.get("OUI_CSV_PATH", "")

def run():
    with app.app_context():
        # ── Ensure demo user exists ───────────────────────────────────────
        user = User.query.filter_by(username="demo").first()
        if user is None:
            user = User(username="demo", email="demo@lanwatch.local", is_admin=True)
            user.set_password("demo1234")
            user.consent_given = True
            user.consent_at = utcnow()
            db.session.add(user)
            db.session.commit()
            print("[OK] Created demo user (username=demo, password=demo1234)")
        else:
            print("  Demo user already exists - skipping creation")

        # ── Run 3 simulated scans ─────────────────────────────────────────
        for scan_num in range(1, 4):
            print(f"\n>> Running demo scan {scan_num}/3 ...")
            raw_devices = generate_demo_scan()

            scan = Scan(
                subnet="192.168.1.0/24",
                status=ScanStatus.RUNNING,
                started_at=utcnow(),
            )
            db.session.add(scan)
            db.session.flush()

            new_device_count = 0
            for dev_data in raw_devices:
                mac = dev_data["mac"].upper()
                ip = dev_data["ip"]
                hostname = dev_data.get("hostname")
                vendor = dev_data.get("vendor") or lookup_vendor(mac, OUI_CSV) or "Unknown"
                device_type = guess_device_type(vendor, hostname)

                device = Device.query.filter_by(mac=mac).first()
                is_new = device is None

                if is_new:
                    device = Device(
                        mac=mac, ip=ip, hostname=hostname,
                        vendor=vendor, device_type=device_type,
                        trust_status=TrustStatus.UNKNOWN,
                        status=DeviceStatus.ONLINE,
                    )
                    db.session.add(device)
                    db.session.flush()
                    db.session.add(DeviceEvent(
                        device_id=device.id,
                        event_type=EventType.FIRST_SEEN,
                        description=f"First seen at {ip}",
                    ))
                    db.session.add(Alert(
                        device_id=device.id,
                        type=AlertType.NEW_DEVICE,
                        message=f"New device: {mac} at {ip} ({vendor})",
                        severity=AlertSeverity.WARNING,
                    ))
                    new_device_count += 1
                else:
                    if device.ip != ip:
                        db.session.add(DeviceEvent(
                            device_id=device.id,
                            event_type=EventType.IP_CHANGED,
                            description=f"IP changed from {device.ip} to {ip}",
                        ))
                        device.ip = ip
                    device.status = DeviceStatus.ONLINE
                    device.last_seen = utcnow()

                db.session.add(ScanResult(
                    scan_id=scan.id, device_id=device.id,
                    ip=ip, is_online=True,
                ))

            scan.finished_at = utcnow()
            scan.devices_found = len(raw_devices)
            scan.new_devices = new_device_count
            scan.status = ScanStatus.COMPLETED
            db.session.commit()
            print(f"  [OK] Scan {scan.id}: {len(raw_devices)} devices, {new_device_count} new")

        # ── Assign varied trust statuses ──────────────────────────────────
        devices = Device.query.all()
        for i, d in enumerate(devices):
            if d.hostname and "gateway" in d.hostname:
                d.trust_status = TrustStatus.TRUSTED
            elif d.hostname and ("unknown" in d.hostname or "hikvision" in d.hostname):
                d.trust_status = TrustStatus.UNTRUSTED
                db.session.add(Alert(
                    device_id=d.id,
                    type=AlertType.UNTRUSTED,
                    message=f"Untrusted device active: {d.display_name} ({d.mac}) at {d.ip}",
                    severity=AlertSeverity.CRITICAL,
                ))
            elif i % 3 == 0:
                d.trust_status = TrustStatus.TRUSTED
        db.session.commit()

        # ── Summary ───────────────────────────────────────────────────────
        print("\n-- Seed complete ------------------------------------------")
        print(f"  Devices : {Device.query.count()}")
        print(f"  Scans   : {Scan.query.count()}")
        print(f"  Alerts  : {Alert.query.count()}")
        print(f"  Trusted : {Device.query.filter_by(trust_status=TrustStatus.TRUSTED).count()}")
        print(f"  Unknown : {Device.query.filter_by(trust_status=TrustStatus.UNKNOWN).count()}")
        print(f"  Untrusted:{Device.query.filter_by(trust_status=TrustStatus.UNTRUSTED).count()}")
        print("\nLogin at http://127.0.0.1:5000/auth/login")
        print("  username: demo")
        print("  password: demo1234")


if __name__ == "__main__":
    run()
