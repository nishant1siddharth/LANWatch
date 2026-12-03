"""
tests/test_subnet_validation.py – subnet validation rules.
"""
import pytest
from app.scanner.network_utils import validate_subnet


class TestValidateSubnet:
    # ── Valid subnets ─────────────────────────────────────────────────────
    def test_valid_192_168_24(self):
        ok, err = validate_subnet("192.168.1.0/24")
        assert ok, err

    def test_valid_10_x_24(self):
        ok, err = validate_subnet("10.0.0.0/24")
        assert ok, err

    def test_valid_172_16_24(self):
        ok, err = validate_subnet("172.16.0.0/24")
        assert ok, err

    def test_valid_exactly_22(self):
        ok, err = validate_subnet("192.168.0.0/22")
        assert ok, err

    # ── Invalid – public ranges ───────────────────────────────────────────
    def test_rejects_public_8_8_8(self):
        ok, err = validate_subnet("8.8.8.0/24")
        assert not ok
        assert "RFC 1918" in err

    def test_rejects_public_1_1_1(self):
        ok, err = validate_subnet("1.1.1.0/24")
        assert not ok

    def test_rejects_public_class_a(self):
        ok, err = validate_subnet("100.64.0.0/24")
        assert not ok

    # ── Invalid – too large ───────────────────────────────────────────────
    def test_rejects_too_large_16(self):
        ok, err = validate_subnet("192.168.0.0/16")
        assert not ok
        assert "too large" in err.lower() or "/" in err

    def test_rejects_too_large_21(self):
        ok, err = validate_subnet("192.168.0.0/21")
        assert not ok

    # ── Invalid notation ─────────────────────────────────────────────────
    def test_rejects_invalid_cidr(self):
        ok, err = validate_subnet("not-a-subnet")
        assert not ok
        assert "Invalid" in err
