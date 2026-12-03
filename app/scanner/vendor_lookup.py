"""
app/scanner/vendor_lookup.py – offline MAC OUI → vendor lookup.
"""
import csv
import logging
import os
from functools import lru_cache
from typing import Optional

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _load_oui_table(csv_path: str) -> dict[str, str]:
    """Load OUI CSV into a dict  {prefix_upper: vendor_name}."""
    table: dict[str, str] = {}
    if not os.path.exists(csv_path):
        logger.warning("OUI CSV not found at %s – vendor lookup disabled.", csv_path)
        return table
    try:
        with open(csv_path, newline="", encoding="utf-8", errors="replace") as fh:
            reader = csv.reader(fh)
            for row in reader:
                if len(row) >= 2:
                    prefix = row[0].strip().upper().replace(":", "").replace("-", "")
                    vendor = row[1].strip()
                    if prefix and vendor:
                        table[prefix] = vendor
        logger.info("Loaded %d OUI entries from %s", len(table), csv_path)
    except Exception as exc:
        logger.error("Failed to load OUI CSV: %s", exc)
    return table


def lookup_vendor(mac: str, csv_path: str) -> Optional[str]:
    """
    Return the vendor name for *mac* using offline OUI table, or None.
    Checks 6-char (OUI-24), 7-char (OUI-28) and 9-char (OUI-36) prefixes.
    """
    if not mac:
        return None
    normalized = mac.upper().replace(":", "").replace("-", "")
    table = _load_oui_table(csv_path)
    # Try longest match first
    for length in (9, 7, 6):
        prefix = normalized[:length]
        if prefix in table:
            return table[prefix]
    return None


def guess_device_type(vendor: Optional[str], hostname: Optional[str]) -> str:
    """
    Best-effort device type classification based on vendor and hostname keywords.
    Returns one of: router, switch, access_point, mobile, computer, printer,
    camera, iot, server, unknown.
    """
    combined = " ".join(
        filter(None, [vendor or "", hostname or ""])
    ).lower()

    # Order matters: more specific types first to avoid false matches.
    # (e.g. "printer" before "computer" so "hp-printer" is caught by printer first)
    patterns = {
        "printer": ["printer", "laserjet", "epson", "canon", "brother", "xerox", "ricoh", "hp inc"],
        "router": ["router", "gateway", "cisco", "netgear", "asus rt", "linksys", "mikrotik", "ubiquiti", "edgerouter", "unifi"],
        "switch": ["switch", "catalyst", "procurve", "netgear gs", "d-link des"],
        "access_point": ["access point", "ap ", "aironet", "unifi ap", "aruba", "ruckus"],
        "mobile": ["iphone", "ipad", "android", "samsung", "huawei", "oneplus", "pixel"],
        "camera": ["camera", "hikvision", "dahua", "axis", "reolink", "amcrest", "foscam"],
        "server": ["server", "esxi", "vmware", "proxmox", "nas", "synology", "qnap"],
        "iot": ["esp", "arduino", "raspberry", "tasmota", "shelly", "sonoff", "tuya", "ring", "nest", "alexa", "echo"],
        "computer": ["intel", "dell", "hewlett packard", "lenovo", "apple", "microsoft", "acer", "asus", "pc", "laptop", "desktop", "macbook"],
    }

    for device_type, keywords in patterns.items():
        if any(kw in combined for kw in keywords):
            return device_type

    return "unknown"
