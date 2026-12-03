"""
app/scans/routes.py – scan history blueprint.
"""
from flask import Blueprint, render_template
from flask_login import login_required

from app.extensions import db
from app.models import Scan, ScanResult, ScanStatus

scans_bp = Blueprint("scans", __name__, url_prefix="/scans")


@scans_bp.route("/")
@login_required
def history():
    """List all scans."""
    scans = Scan.query.order_by(Scan.started_at.desc()).all()
    return render_template("scans/history.html", scans=scans)


@scans_bp.route("/<int:scan_id>")
@login_required
def detail(scan_id: int):
    """Single scan detail view."""
    scan = db.get_or_404(Scan, scan_id)
    results = (
        ScanResult.query.filter_by(scan_id=scan_id)
        .join(ScanResult.device)
        .all()
    )
    # Build diff against previous scan
    diff = _build_scan_diff(scan)
    return render_template(
        "scans/detail.html",
        scan=scan,
        results=results,
        diff=diff,
    )


def _build_scan_diff(scan: Scan) -> dict:
    """Compare *scan* with the immediately previous completed scan."""
    if scan.status != ScanStatus.COMPLETED:
        return {}

    prev = (
        Scan.query.filter(
            Scan.id < scan.id,
            Scan.status == ScanStatus.COMPLETED,
        )
        .order_by(Scan.started_at.desc())
        .first()
    )
    if not prev:
        return {}

    current_macs = {sr.device.mac: sr for sr in scan.results}
    prev_macs = {sr.device.mac: sr for sr in prev.results}

    new_devices = [
        current_macs[m].device
        for m in current_macs
        if m not in prev_macs
    ]
    missing_devices = [
        prev_macs[m].device
        for m in prev_macs
        if m not in current_macs
    ]
    ip_changed = []
    for mac in current_macs:
        if mac in prev_macs and current_macs[mac].ip != prev_macs[mac].ip:
            ip_changed.append({
                "device": current_macs[mac].device,
                "old_ip": prev_macs[mac].ip,
                "new_ip": current_macs[mac].ip,
            })

    return {
        "prev_scan": prev,
        "new": new_devices,
        "missing": missing_devices,
        "ip_changed": ip_changed,
    }
