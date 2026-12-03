"""
tests/test_device_trust.py – trust status changes and new-device detection.
"""
import pytest


class TestTrustStatus:
    def test_trust_values(self):
        from app.models import TrustStatus
        assert TrustStatus.TRUSTED == "trusted"
        assert TrustStatus.UNKNOWN == "unknown"
        assert TrustStatus.UNTRUSTED == "untrusted"

    def test_device_default_trust_is_unknown(self, app):
        with app.app_context():
            from app.extensions import db
            from app.models import Device, TrustStatus

            d = Device(mac="00:11:22:33:44:55", ip="192.168.1.100")
            db.session.add(d)
            db.session.commit()
            assert d.trust_status == TrustStatus.UNKNOWN
            db.session.delete(d)
            db.session.commit()

    def test_set_trusted(self, app):
        with app.app_context():
            from app.extensions import db
            from app.models import Device, TrustStatus

            d = Device(mac="00:11:22:33:44:66", ip="192.168.1.101")
            db.session.add(d)
            db.session.commit()
            d.trust_status = TrustStatus.TRUSTED
            db.session.commit()
            assert d.trust_status == TrustStatus.TRUSTED
            db.session.delete(d)
            db.session.commit()

    def test_set_untrusted(self, app):
        with app.app_context():
            from app.extensions import db
            from app.models import Device, TrustStatus

            d = Device(mac="00:11:22:33:44:77", ip="192.168.1.102")
            db.session.add(d)
            db.session.commit()
            d.trust_status = TrustStatus.UNTRUSTED
            db.session.commit()
            assert d.trust_status == TrustStatus.UNTRUSTED
            db.session.delete(d)
            db.session.commit()


class TestNewDeviceDetection:
    def test_new_device_flagged_as_unknown(self, app):
        """Devices added via scan default to unknown trust."""
        with app.app_context():
            from app.extensions import db
            from app.models import Device, TrustStatus

            d = Device(mac="AA:BB:CC:11:22:99", ip="192.168.1.200")
            db.session.add(d)
            db.session.commit()
            assert d.trust_status == TrustStatus.UNKNOWN
            db.session.delete(d)
            db.session.commit()

    def test_mac_uniqueness_constraint(self, app):
        """Two devices with the same MAC should raise an integrity error."""
        import sqlalchemy.exc
        with app.app_context():
            from app.extensions import db
            from app.models import Device

            d1 = Device(mac="DE:AD:BE:EF:00:01", ip="192.168.1.50")
            d2 = Device(mac="DE:AD:BE:EF:00:01", ip="192.168.1.51")
            db.session.add(d1)
            db.session.commit()
            db.session.add(d2)
            with pytest.raises(Exception):  # IntegrityError
                db.session.commit()
            db.session.rollback()
            db.session.delete(d1)
            db.session.commit()
