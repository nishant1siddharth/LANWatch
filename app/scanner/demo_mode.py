"""
app/scanner/demo_mode.py – synthetic device generator for demo/cloud environments.

Generates a realistic pool of devices that "appear", "disappear" and change
IP addresses across scans, so every LANWatch feature is demonstrable without a
real LAN.
"""
import random
import socket
from datetime import datetime, timezone
from typing import Any

# ---------------------------------------------------------------------------
# Static "seed" device pool – realistic MAC / hostname / vendor combinations
# ---------------------------------------------------------------------------
_DEVICE_POOL: list[dict[str, Any]] = [
    {"mac": "AA:BB:CC:11:22:01", "hostname": "gateway.local",    "vendor": "Cisco Systems",       "base_ip": "192.168.1.1",   "always_on": True},
    {"mac": "AA:BB:CC:11:22:02", "hostname": "desktop-alice",    "vendor": "Intel Corporate",      "base_ip": "192.168.1.10",  "always_on": False},
    {"mac": "AA:BB:CC:11:22:03", "hostname": "laptop-bob",       "vendor": "Dell Inc.",            "base_ip": "192.168.1.11",  "always_on": False},
    {"mac": "AA:BB:CC:11:22:04", "hostname": "iphone-carol",     "vendor": "Apple, Inc.",          "base_ip": "192.168.1.20",  "always_on": False},
    {"mac": "AA:BB:CC:11:22:05", "hostname": "android-dave",     "vendor": "Samsung Electronics",  "base_ip": "192.168.1.21",  "always_on": False},
    {"mac": "AA:BB:CC:11:22:06", "hostname": "hp-printer",       "vendor": "HP Inc.",              "base_ip": "192.168.1.30",  "always_on": True},
    {"mac": "AA:BB:CC:11:22:07", "hostname": "nas-storage",      "vendor": "Synology Inc.",        "base_ip": "192.168.1.50",  "always_on": True},
    {"mac": "AA:BB:CC:11:22:08", "hostname": "raspberry-pi",     "vendor": "Raspberry Pi Ltd",     "base_ip": "192.168.1.51",  "always_on": False},
    {"mac": "AA:BB:CC:11:22:09", "hostname": "smart-tv",         "vendor": "Samsung Electronics",  "base_ip": "192.168.1.60",  "always_on": False},
    {"mac": "AA:BB:CC:11:22:0A", "hostname": "echo-dot",         "vendor": "Amazon Technologies",  "base_ip": "192.168.1.61",  "always_on": False},
    {"mac": "AA:BB:CC:11:22:0B", "hostname": "unifi-ap",         "vendor": "Ubiquiti Inc.",        "base_ip": "192.168.1.2",   "always_on": True},
    {"mac": "AA:BB:CC:11:22:0C", "hostname": "iot-sensor-01",    "vendor": "Espressif Inc.",       "base_ip": "192.168.1.70",  "always_on": False},
    {"mac": "AA:BB:CC:11:22:0D", "hostname": "unknown-device",   "vendor": "Unknown",              "base_ip": "192.168.1.99",  "always_on": False},
    {"mac": "AA:BB:CC:11:22:0E", "hostname": "macbook-eve",      "vendor": "Apple, Inc.",          "base_ip": "192.168.1.12",  "always_on": False},
    {"mac": "AA:BB:CC:11:22:0F", "hostname": "hikvision-cam",    "vendor": "Hangzhou Hikvision",   "base_ip": "192.168.1.80",  "always_on": False},
]

DEMO_SUBNET = "192.168.1.0/24"


def _online_probability(device: dict) -> float:
    """Higher probability for 'always_on' devices."""
    return 1.0 if device.get("always_on") else random.uniform(0.4, 0.95)


def generate_demo_scan() -> list[dict[str, Any]]:
    """
    Return a list of discovered device dicts for one simulated scan.
    Each dict has: mac, ip, hostname, vendor, is_online.
    """
    results = []
    for dev in _DEVICE_POOL:
        if random.random() <= _online_probability(dev):
            # Occasionally give a device a slightly different IP (DHCP churn)
            ip = dev["base_ip"]
            if not dev.get("always_on") and random.random() < 0.05:
                base = ip.rsplit(".", 1)[0]
                ip = f"{base}.{random.randint(100, 200)}"
            results.append(
                {
                    "mac": dev["mac"],
                    "ip": ip,
                    "hostname": dev["hostname"],
                    "vendor": dev["vendor"],
                    "is_online": True,
                }
            )
    return results
