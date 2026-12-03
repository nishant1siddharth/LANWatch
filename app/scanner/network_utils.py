"""
app/scanner/network_utils.py – detect local subnet, validate ranges.
"""
import ipaddress
import logging
import socket
from typing import Optional

logger = logging.getLogger(__name__)

# RFC 1918 private ranges
_PRIVATE_NETWORKS = [
    ipaddress.IPv4Network("10.0.0.0/8"),
    ipaddress.IPv4Network("172.16.0.0/12"),
    ipaddress.IPv4Network("192.168.0.0/16"),
]


def is_private_ip(ip: str) -> bool:
    """Return True if *ip* is an RFC 1918 private address."""
    try:
        addr = ipaddress.IPv4Address(ip)
        return any(addr in net for net in _PRIVATE_NETWORKS)
    except ValueError:
        return False


def validate_subnet(subnet: str) -> tuple[bool, str]:
    """
    Validate that *subnet* is:
    - A valid CIDR notation
    - Within RFC 1918 private ranges
    - No larger than /22 (1022 hosts max)

    Returns (is_valid, error_message).
    """
    try:
        net = ipaddress.IPv4Network(subnet, strict=False)
    except ValueError as exc:
        return False, f"Invalid CIDR notation: {exc}"

    if net.prefixlen < 22:
        return False, (
            f"Subnet /{net.prefixlen} is too large (max /22 = 1022 hosts). "
            "Only scan subnets you are authorized for."
        )

    if not any(net.subnet_of(priv) for priv in _PRIVATE_NETWORKS):
        return False, (
            f"{subnet} is not within a private RFC 1918 range "
            "(10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16). "
            "Public network scanning is not allowed."
        )

    return True, ""


def get_local_subnet() -> Optional[str]:
    """
    Auto-detect the local machine's primary private subnet.
    Returns e.g. '192.168.1.0/24' or None.
    """
    # Try psutil first (most reliable)
    try:
        import psutil

        for iface, addrs in psutil.net_if_addrs().items():
            for addr in addrs:
                if addr.family == socket.AF_INET and is_private_ip(addr.address):
                    # Build subnet from IP + netmask
                    try:
                        net = ipaddress.IPv4Network(
                            f"{addr.address}/{addr.netmask}", strict=False
                        )
                        if net.prefixlen >= 22:
                            logger.info("Detected subnet %s on %s", net, iface)
                            return str(net)
                        elif net.prefixlen >= 16:
                            # Too large to scan at once; use /24 of the host addr
                            host = ipaddress.IPv4Address(addr.address)
                            octets = str(host).rsplit(".", 1)[0]
                            fallback = f"{octets}.0/24"
                            logger.info(
                                "Subnet %s is large; using %s on %s",
                                net,
                                fallback,
                                iface,
                            )
                            return fallback
                    except Exception:
                        continue
    except ImportError:
        pass

    # Fallback: socket connect trick
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        if is_private_ip(ip):
            octets = ip.rsplit(".", 1)[0]
            return f"{octets}.0/24"
    except Exception:
        pass

    return None
