"""
app/scanner/arp_scan.py – ARP discovery and fallback ping+arp-table sweep.
"""
import logging
import os
import platform
import re
import socket
import subprocess
from typing import Any, Optional

logger = logging.getLogger(__name__)

# ── Scapy privilege / availability detection ──────────────────────────────────

_SCAPY_AVAILABLE: Optional[bool] = None
_SCAPY_PRIVILEGE: Optional[bool] = None


def _check_scapy() -> tuple[bool, bool]:
    """
    Returns (available, privileged).
    - available: Scapy can be imported.
    - privileged: running as root/admin.
    """
    global _SCAPY_AVAILABLE, _SCAPY_PRIVILEGE

    if _SCAPY_AVAILABLE is not None:
        return _SCAPY_AVAILABLE, _SCAPY_PRIVILEGE  # type: ignore[return-value]

    # Check privilege
    if platform.system() == "Windows":
        try:
            import ctypes
            _SCAPY_PRIVILEGE = bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            _SCAPY_PRIVILEGE = False
    else:
        _SCAPY_PRIVILEGE = os.geteuid() == 0  # type: ignore[attr-defined]

    # Check Scapy import
    try:
        import scapy.all  # noqa: F401
        _SCAPY_AVAILABLE = True
    except (ImportError, OSError):
        _SCAPY_AVAILABLE = False
        logger.warning("Scapy not available – will use ping+arp fallback.")

    return _SCAPY_AVAILABLE, _SCAPY_PRIVILEGE  # type: ignore[return-value]


def scapy_status() -> dict[str, Any]:
    """Return a status dict for the UI capability check."""
    available, privileged = _check_scapy()
    return {"available": available, "privileged": privileged}


# ── ARP scan via Scapy ────────────────────────────────────────────────────────

def _scapy_arp_scan(subnet: str, timeout: int, retries: int) -> list[dict[str, Any]]:
    """Perform an ARP sweep using Scapy. Returns list of {ip, mac} dicts."""
    from scapy.all import ARP, Ether, srp  # type: ignore[import]

    arp = ARP(pdst=subnet)
    ether = Ether(dst="ff:ff:ff:ff:ff:ff")
    packet = ether / arp
    answered, _ = srp(packet, timeout=timeout, retry=retries, verbose=False)

    results = []
    for sent, received in answered:
        results.append({"ip": received.psrc, "mac": received.hwsrc.upper()})
    return results


# ── Fallback: ping sweep + system ARP table ───────────────────────────────────

def _ping(ip: str) -> bool:
    """Ping a single host. Returns True if reachable."""
    try:
        if platform.system() == "Windows":
            cmd = ["ping", "-n", "1", "-w", "500", ip]
        else:
            cmd = ["ping", "-c", "1", "-W", "1", ip]
        result = subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
        return result.returncode == 0
    except Exception:
        return False


def _parse_arp_table() -> dict[str, str]:
    """Parse the system ARP table. Returns {ip: mac}."""
    table: dict[str, str] = {}
    try:
        if platform.system() == "Windows":
            out = subprocess.check_output(["arp", "-a"], timeout=10, text=True, errors="replace")
            # Windows: "192.168.1.1   aa-bb-cc-dd-ee-ff   dynamic"
            for line in out.splitlines():
                m = re.search(
                    r"(\d+\.\d+\.\d+\.\d+)\s+([\da-fA-F]{2}[-:][\da-fA-F]{2}[-:][\da-fA-F]{2}[-:][\da-fA-F]{2}[-:][\da-fA-F]{2}[-:][\da-fA-F]{2})",
                    line,
                )
                if m:
                    ip = m.group(1)
                    mac = m.group(2).upper().replace("-", ":")
                    table[ip] = mac
        else:
            # Try 'ip neigh' first, fall back to 'arp -a'
            try:
                out = subprocess.check_output(
                    ["ip", "neigh"], timeout=10, text=True, errors="replace"
                )
                for line in out.splitlines():
                    parts = line.split()
                    if len(parts) >= 5 and re.match(r"[\da-fA-F:]{17}", parts[4]):
                        table[parts[0]] = parts[4].upper()
            except (FileNotFoundError, subprocess.CalledProcessError):
                out = subprocess.check_output(
                    ["arp", "-a"], timeout=10, text=True, errors="replace"
                )
                for line in out.splitlines():
                    m = re.search(
                        r"\((\d+\.\d+\.\d+\.\d+)\) at ([\da-fA-F:]{17})",
                        line,
                    )
                    if m:
                        table[m.group(1)] = m.group(2).upper()
    except Exception as exc:
        logger.warning("ARP table parse failed: %s", exc)
    return table


def _fallback_scan(subnet: str, timeout: int) -> list[dict[str, Any]]:
    """Ping sweep + ARP table harvest (no Scapy required)."""
    import ipaddress
    from concurrent.futures import ThreadPoolExecutor, as_completed

    net = ipaddress.IPv4Network(subnet, strict=False)
    hosts = [str(h) for h in net.hosts()]

    # Parallel ping to populate ARP cache
    max_workers = min(64, len(hosts))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(_ping, ip): ip for ip in hosts}
        for _ in as_completed(futures):
            pass  # just populate the ARP cache

    arp_table = _parse_arp_table()
    results = []
    for ip, mac in arp_table.items():
        try:
            if ipaddress.IPv4Address(ip) in net:
                results.append({"ip": ip, "mac": mac})
        except ValueError:
            pass
    return results


# ── Hostname resolution ───────────────────────────────────────────────────────

def resolve_hostname(ip: str) -> Optional[str]:
    """Reverse-DNS lookup with a short timeout."""
    try:
        return socket.gethostbyaddr(ip)[0]
    except (socket.herror, socket.gaierror, OSError):
        return None


# ── Public scan entry point ───────────────────────────────────────────────────

def run_arp_scan(
    subnet: str,
    timeout: int = 3,
    retries: int = 1,
) -> tuple[list[dict[str, Any]], str]:
    """
    Scan *subnet* and return (results, method_used).
    results: list of {ip, mac} dicts.
    method_used: 'scapy' | 'fallback'
    """
    available, privileged = _check_scapy()

    if available and privileged:
        try:
            results = _scapy_arp_scan(subnet, timeout, retries)
            return results, "scapy"
        except Exception as exc:
            logger.error("Scapy scan failed: %s – trying fallback", exc)

    results = _fallback_scan(subnet, timeout)
    return results, "fallback"
