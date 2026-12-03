"""
tests/test_vendor_lookup.py – MAC vendor lookup and device type guessing.
"""
import os
import pytest

# Path to the bundled OUI CSV
_HERE = os.path.dirname(__file__)
OUI_CSV = os.path.join(_HERE, "..", "data", "oui.csv")


class TestVendorLookup:
    def test_known_cisco_mac(self):
        from app.scanner.vendor_lookup import lookup_vendor
        vendor = lookup_vendor("00:16:36:AB:CD:EF", OUI_CSV)
        assert vendor is not None
        assert "Cisco" in vendor

    def test_known_apple_mac(self):
        from app.scanner.vendor_lookup import lookup_vendor
        vendor = lookup_vendor("00:0A:95:12:34:56", OUI_CSV)
        assert vendor is not None
        assert "Apple" in vendor

    def test_unknown_mac_returns_none(self):
        from app.scanner.vendor_lookup import lookup_vendor
        vendor = lookup_vendor("AA:BB:CC:DD:EE:FF", OUI_CSV)
        # Not in the table, should return None
        assert vendor is None

    def test_mac_with_dashes(self):
        from app.scanner.vendor_lookup import lookup_vendor
        vendor = lookup_vendor("00-16-36-AB-CD-EF", OUI_CSV)
        assert vendor is not None

    def test_empty_mac(self):
        from app.scanner.vendor_lookup import lookup_vendor
        vendor = lookup_vendor("", OUI_CSV)
        assert vendor is None

    def test_missing_csv(self):
        from app.scanner.vendor_lookup import lookup_vendor
        vendor = lookup_vendor("00:16:36:AB:CD:EF", "/nonexistent/path.csv")
        assert vendor is None


class TestGuessDeviceType:
    def test_cisco_router(self):
        from app.scanner.vendor_lookup import guess_device_type
        assert guess_device_type("Cisco Systems", "router.local") == "router"

    def test_apple_mobile(self):
        from app.scanner.vendor_lookup import guess_device_type
        assert guess_device_type("Apple, Inc.", "iphone-carol") == "mobile"

    def test_hp_printer(self):
        from app.scanner.vendor_lookup import guess_device_type
        assert guess_device_type("HP Inc.", "hp-printer") == "printer"

    def test_synology_server(self):
        from app.scanner.vendor_lookup import guess_device_type
        assert guess_device_type("Synology Inc.", "nas-storage") == "server"

    def test_espressif_iot(self):
        from app.scanner.vendor_lookup import guess_device_type
        assert guess_device_type("Espressif Inc.", "iot-sensor") == "iot"

    def test_unknown(self):
        from app.scanner.vendor_lookup import guess_device_type
        result = guess_device_type(None, None)
        assert result == "unknown"
