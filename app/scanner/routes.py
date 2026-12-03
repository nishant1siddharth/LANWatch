"""
app/scanner/routes.py – scanner blueprint (trigger scan, status SSE).
"""
import json

from flask import Blueprint, Response, current_app, flash, jsonify, redirect, url_for
from flask_login import login_required

from app.scanner.arp_scan import scapy_status
from app.scanner.scan_service import get_scan_state, trigger_scan

scanner_bp = Blueprint("scanner", __name__, url_prefix="/scanner")


@scanner_bp.route("/scan", methods=["POST"])
@login_required
def start_scan():
    """Manually trigger a network scan."""
    started = trigger_scan(current_app._get_current_object())
    if started:
        flash("Scan started. Results will appear shortly.", "info")
    else:
        state = get_scan_state()
        if state["running"]:
            flash("A scan is already in progress.", "warning")
        else:
            flash(state.get("message", "Could not start scan."), "danger")
    return redirect(url_for("scans.history"))


@scanner_bp.route("/status")
@login_required
def scan_status():
    """JSON endpoint polled by the frontend for live progress."""
    return jsonify(get_scan_state())


@scanner_bp.route("/capability")
@login_required
def capability():
    """Return Scapy availability info."""
    return jsonify(scapy_status())
