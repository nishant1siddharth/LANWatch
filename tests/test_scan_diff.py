"""
tests/test_scan_diff.py – scan change-detection diff logic.
"""
import pytest


class TestScanDiff:
    """Test the diff logic from app/scans/routes.py."""

    def _make_scan_result_stub(self, mac: str, ip: str):
        """Helper: return a simple object mimicking ScanResult + Device."""
        class _Device:
            def __init__(self, m, i):
                self.mac = m
                self.ip = i
                self.vendor = "TestVendor"
                @property
                def display_name(self):
                    return i
        class _SR:
            def __init__(self, m, i):
                self.device = _Device(m, i)
                self.ip = i
        return _SR(mac, ip)

    def test_new_devices_detected(self):
        from app.scans.routes import _build_scan_diff
        # We'll test the helper logic directly by inspecting what it returns
        # for real Scan objects via in-memory DB
        pass  # Covered by integration via test_scan_integration

    def test_no_diff_when_no_previous_scan(self, app):
        """If there is no previous scan, diff should be empty."""
        with app.app_context():
            from app.extensions import db
            from app.models import Scan, ScanStatus
            from app.scans.routes import _build_scan_diff

            scan = Scan(subnet="192.168.1.0/24", status=ScanStatus.RUNNING)
            db.session.add(scan)
            db.session.commit()

            diff = _build_scan_diff(scan)
            assert diff == {}

            db.session.delete(scan)
            db.session.commit()

    def test_diff_identifies_new_device(self, app):
        """Create two scans; second has a new device; diff should catch it."""
        with app.app_context():
            from app.extensions import db
            from app.models import (
                Device, Scan, ScanResult, ScanStatus
            )
            from app.scans.routes import _build_scan_diff

            # Scan 1 – device A
            d_a = Device(mac="AA:00:00:00:00:01", ip="192.168.1.10")
            db.session.add(d_a)

            scan1 = Scan(subnet="192.168.1.0/24", status=ScanStatus.COMPLETED)
            db.session.add(scan1)
            db.session.flush()
            sr1 = ScanResult(scan_id=scan1.id, device_id=d_a.id, ip="192.168.1.10", is_online=True)
            db.session.add(sr1)
            db.session.commit()

            # Scan 2 – device A + new device B
            d_b = Device(mac="AA:00:00:00:00:02", ip="192.168.1.11")
            db.session.add(d_b)
            scan2 = Scan(subnet="192.168.1.0/24", status=ScanStatus.COMPLETED)
            db.session.add(scan2)
            db.session.flush()
            sr2a = ScanResult(scan_id=scan2.id, device_id=d_a.id, ip="192.168.1.10", is_online=True)
            sr2b = ScanResult(scan_id=scan2.id, device_id=d_b.id, ip="192.168.1.11", is_online=True)
            db.session.add_all([sr2a, sr2b])
            db.session.commit()

            diff = _build_scan_diff(scan2)
            new_macs = [d.mac for d in diff.get("new", [])]
            assert "AA:00:00:00:00:02" in new_macs

            # Cleanup
            db.session.delete(sr2b)
            db.session.delete(sr2a)
            db.session.delete(sr1)
            db.session.delete(scan2)
            db.session.delete(scan1)
            db.session.delete(d_b)
            db.session.delete(d_a)
            db.session.commit()
