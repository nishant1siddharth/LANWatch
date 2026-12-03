"""
app/alerts/routes.py – alerts management blueprint.
"""
from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import login_required

from app.extensions import db
from app.models import Alert, AlertSeverity

alerts_bp = Blueprint("alerts", __name__, url_prefix="/alerts")

SEVERITY_BADGES = {
    AlertSeverity.INFO: "info",
    AlertSeverity.WARNING: "warning",
    AlertSeverity.CRITICAL: "danger",
}


@alerts_bp.route("/")
@login_required
def index():
    """List all alerts with filter."""
    severity_filter = request.args.get("severity", "")
    read_filter = request.args.get("read", "")

    query = Alert.query
    if severity_filter:
        query = query.filter(Alert.severity == severity_filter)
    if read_filter == "unread":
        query = query.filter(Alert.is_read == False)  # noqa: E712
    elif read_filter == "read":
        query = query.filter(Alert.is_read == True)   # noqa: E712

    alerts = query.order_by(Alert.created_at.desc()).all()
    return render_template(
        "alerts/index.html",
        alerts=alerts,
        severity_filter=severity_filter,
        read_filter=read_filter,
        severity_badges=SEVERITY_BADGES,
    )


@alerts_bp.route("/<int:alert_id>/read", methods=["POST"])
@login_required
def mark_read(alert_id: int):
    alert = db.get_or_404(Alert, alert_id)
    alert.is_read = True
    db.session.commit()
    return jsonify({"ok": True})


@alerts_bp.route("/<int:alert_id>/resolve", methods=["POST"])
@login_required
def resolve(alert_id: int):
    alert = db.get_or_404(Alert, alert_id)
    alert.is_read = True
    alert.is_resolved = True
    db.session.commit()
    flash("Alert resolved.", "success")
    return redirect(url_for("alerts.index"))


@alerts_bp.route("/mark-all-read", methods=["POST"])
@login_required
def mark_all_read():
    Alert.query.filter_by(is_read=False).update({"is_read": True})
    db.session.commit()
    flash("All alerts marked as read.", "success")
    return redirect(url_for("alerts.index"))


@alerts_bp.route("/<int:alert_id>/delete", methods=["POST"])
@login_required
def delete(alert_id: int):
    alert = db.get_or_404(Alert, alert_id)
    db.session.delete(alert)
    db.session.commit()
    flash("Alert deleted.", "success")
    return redirect(url_for("alerts.index"))
