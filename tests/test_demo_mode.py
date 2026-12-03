"""
tests/test_demo_mode.py – demo mode scan generation.
"""
import pytest


class TestDemoMode:
    def test_generate_demo_scan_returns_list(self):
        from app.scanner.demo_mode import generate_demo_scan
        results = generate_demo_scan()
        assert isinstance(results, list)
        assert len(results) > 0

    def test_demo_devices_have_required_fields(self):
        from app.scanner.demo_mode import generate_demo_scan
        results = generate_demo_scan()
        for dev in results:
            assert "mac" in dev
            assert "ip" in dev
            assert "hostname" in dev
            assert "vendor" in dev
            assert "is_online" in dev

    def test_demo_always_on_device_present(self):
        """Gateway (always_on) should appear in every scan."""
        from app.scanner.demo_mode import generate_demo_scan
        # Run multiple times to verify
        for _ in range(5):
            results = generate_demo_scan()
            macs = [d["mac"] for d in results]
            assert "AA:BB:CC:11:22:01" in macs, "Gateway should always be present"

    def test_demo_subnet_constant(self):
        from app.scanner.demo_mode import DEMO_SUBNET
        assert DEMO_SUBNET == "192.168.1.0/24"

    def test_demo_devices_in_valid_subnet(self):
        import ipaddress
        from app.scanner.demo_mode import generate_demo_scan, DEMO_SUBNET
        net = ipaddress.IPv4Network(DEMO_SUBNET)
        results = generate_demo_scan()
        for dev in results:
            addr = ipaddress.IPv4Address(dev["ip"])
            assert addr in net, f"Demo device IP {dev['ip']} outside subnet {DEMO_SUBNET}"
