"""
app/dashboard/routes.py – dashboard and analytics blueprint.
"""
from collections import Counter

from flask import Blueprint, jsonify, render_template
from flask_login import login_required

from app.extensions import db
from app.models import (
    Alert,
    Device,
    DeviceStatus,
    Scan,
    ScanResult,
    ScanStatus,
    TrustStatus,
)
from app.scanner.network_utils import get_local_subnet
from app.scanner.arp_scan import scapy_status

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/")


@dashboard_bp.route("/")
@login_required
def index():
    """Main dashboard view."""
    from flask_login import current_user
    if not current_user.consent_given:
        from flask import redirect, url_for
        return redirect(url_for("auth.consent"))

    stats = _get_stats()
    recent_alerts = (
        Alert.query.filter_by(is_read=False)
        .order_by(Alert.created_at.desc())
        .limit(5)
        .all()
    )
    recent_scans = Scan.query.order_by(Scan.started_at.desc()).limit(5).all()
    capability = scapy_status()
    local_subnet = get_local_subnet()

    return render_template(
        "dashboard/index.html",
        stats=stats,
        recent_alerts=recent_alerts,
        recent_scans=recent_scans,
        capability=capability,
        local_subnet=local_subnet,
    )


@dashboard_bp.route("/api/dashboard/stats")
@login_required
def api_stats():
    return jsonify(_get_stats())


@dashboard_bp.route("/api/dashboard/charts")
@login_required
def api_charts():
    """Return all chart data as JSON."""
    return jsonify(_get_chart_data())


@dashboard_bp.route("/topology")
@login_required
def topology():
    """Network topology map page."""
    devices = Device.query.all()
    return render_template("dashboard/topology.html", devices=devices)


@dashboard_bp.route("/api/topology")
@login_required
def api_topology():
    """Topology data for vis-network."""
    devices = Device.query.all()
    nodes = []
    edges = []

    # Gateway detection: lowest IP or first device
    gateway_id = None
    for d in devices:
        if d.ip.endswith(".1"):
            gateway_id = d.id
            break
    if not gateway_id and devices:
        gateway_id = devices[0].id

    color_map = {
        TrustStatus.TRUSTED: "#22c55e",
        TrustStatus.UNKNOWN: "#f59e0b",
        TrustStatus.UNTRUSTED: "#ef4444",
    }

    for d in devices:
        is_gateway = d.id == gateway_id
        nodes.append({
            "id": d.id,
            "label": d.display_name,
            "title": f"{d.mac}\n{d.ip}\n{d.vendor or ''}",
            "color": {
                "background": color_map.get(d.trust_status, "#f59e0b"),
                "border": "#1e293b",
            },
            "shape": "diamond" if is_gateway else "dot",
            "size": 30 if is_gateway else 18,
            "font": {"color": "#1e293b"},
        })
        if not is_gateway and gateway_id:
            edges.append({"from": gateway_id, "to": d.id})

    return jsonify({"nodes": nodes, "edges": edges})


# ── Internal helpers ──────────────────────────────────────────────────────────

def _get_stats() -> dict:
    total = Device.query.count()
    online = Device.query.filter_by(status=DeviceStatus.ONLINE).count()
    offline = Device.query.filter_by(status=DeviceStatus.OFFLINE).count()
    unknown_trust = Device.query.filter_by(trust_status=TrustStatus.UNKNOWN).count()
    untrusted = Device.query.filter_by(trust_status=TrustStatus.UNTRUSTED).count()
    trusted = Device.query.filter_by(trust_status=TrustStatus.TRUSTED).count()
    unread_alerts = Alert.query.filter_by(is_read=False).count()
    total_scans = Scan.query.filter_by(status=ScanStatus.COMPLETED).count()
    last_scan = Scan.query.order_by(Scan.started_at.desc()).first()
    return {
        "total": total,
        "online": online,
        "offline": offline,
        "unknown_trust": unknown_trust,
        "untrusted": untrusted,
        "trusted": trusted,
        "unread_alerts": unread_alerts,
        "total_scans": total_scans,
        "last_scan_time": last_scan.started_at.isoformat() if last_scan else None,
    }


def _get_chart_data() -> dict:
    devices = Device.query.all()
    scans = Scan.query.filter_by(status=ScanStatus.COMPLETED).order_by(Scan.started_at).limit(20).all()

    # Online/Offline doughnut
    online_count = sum(1 for d in devices if d.status == DeviceStatus.ONLINE)
    offline_count = len(devices) - online_count

    # Trust distribution
    trust_counts = Counter(d.trust_status for d in devices)

    # Devices per scan (line chart)
    scan_labels = [s.started_at.strftime("%m/%d %H:%M") for s in scans]
    scan_device_counts = [s.devices_found for s in scans]

    # Vendor bar chart (top 8)
    vendor_counts = Counter(d.vendor or "Unknown" for d in devices)
    top_vendors = vendor_counts.most_common(8)
    vendor_labels = [v[0] for v in top_vendors]
    vendor_values = [v[1] for v in top_vendors]

    return {
        "online_offline": {"online": online_count, "offline": offline_count},
        "trust": {
            "trusted": trust_counts.get(TrustStatus.TRUSTED, 0),
            "unknown": trust_counts.get(TrustStatus.UNKNOWN, 0),
            "untrusted": trust_counts.get(TrustStatus.UNTRUSTED, 0),
        },
        "scan_history": {"labels": scan_labels, "data": scan_device_counts},
        "vendors": {"labels": vendor_labels, "data": vendor_values},
    }
