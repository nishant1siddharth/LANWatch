"""
app/devices/routes.py – device inventory blueprint.
"""
from flask import (
    Blueprint,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import login_required

from app.extensions import db
from app.models import Device, DeviceEvent, EventType, TrustStatus, utcnow

devices_bp = Blueprint("devices", __name__, url_prefix="/devices")

TRUST_LABELS = {
    TrustStatus.TRUSTED: ("Trusted", "success"),
    TrustStatus.UNKNOWN: ("Unknown", "warning"),
    TrustStatus.UNTRUSTED: ("Untrusted", "danger"),
}


@devices_bp.route("/")
@login_required
def index():
    """Device inventory list with search and filter."""
    q = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "")
    trust_filter = request.args.get("trust", "")

    query = Device.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(
                Device.ip.ilike(like),
                Device.mac.ilike(like),
                Device.hostname.ilike(like),
                Device.name.ilike(like),
                Device.vendor.ilike(like),
            )
        )
    if status_filter:
        query = query.filter(Device.status == status_filter)
    if trust_filter:
        query = query.filter(Device.trust_status == trust_filter)

    devices = query.order_by(Device.last_seen.desc()).all()
    return render_template(
        "devices/index.html",
        devices=devices,
        q=q,
        status_filter=status_filter,
        trust_filter=trust_filter,
        trust_labels=TRUST_LABELS,
    )


@devices_bp.route("/<int:device_id>")
@login_required
def detail(device_id: int):
    """Device detail page with timeline."""
    device = db.get_or_404(Device, device_id)
    events = (
        DeviceEvent.query.filter_by(device_id=device_id)
        .order_by(DeviceEvent.timestamp.desc())
        .limit(50)
        .all()
    )
    return render_template(
        "devices/detail.html",
        device=device,
        events=events,
        trust_labels=TRUST_LABELS,
    )


@devices_bp.route("/<int:device_id>/edit", methods=["GET", "POST"])
@login_required
def edit(device_id: int):
    """Edit device name, notes, trust status."""
    device = db.get_or_404(Device, device_id)
    if request.method == "POST":
        new_name = request.form.get("name", "").strip() or None
        new_notes = request.form.get("notes", "").strip() or None
        new_trust = request.form.get("trust_status", device.trust_status)

        if new_trust not in (TrustStatus.TRUSTED, TrustStatus.UNKNOWN, TrustStatus.UNTRUSTED):
            flash("Invalid trust status.", "danger")
            return redirect(url_for("devices.edit", device_id=device_id))

        # Record name change event
        if new_name and new_name != device.name:
            db.session.add(DeviceEvent(
                device_id=device.id,
                event_type=EventType.NAME_CHANGED,
                description=f"Name changed to '{new_name}'",
            ))

        # Record trust change event
        if new_trust != device.trust_status:
            db.session.add(DeviceEvent(
                device_id=device.id,
                event_type=EventType.TRUST_CHANGED,
                description=f"Trust status changed from {device.trust_status} to {new_trust}",
            ))

        device.name = new_name
        device.notes = new_notes
        device.trust_status = new_trust
        db.session.commit()
        flash("Device updated.", "success")
        return redirect(url_for("devices.detail", device_id=device_id))

    return render_template(
        "devices/edit.html",
        device=device,
        trust_options=list(TRUST_LABELS.keys()),
    )


@devices_bp.route("/<int:device_id>/delete", methods=["POST"])
@login_required
def delete(device_id: int):
    """Delete a device from the inventory."""
    device = db.get_or_404(Device, device_id)
    db.session.delete(device)
    db.session.commit()
    flash(f"Device {device.mac} removed from inventory.", "success")
    return redirect(url_for("devices.index"))


@devices_bp.route("/<int:device_id>/trust", methods=["POST"])
@login_required
def set_trust(device_id: int):
    """Quick trust-status toggle (AJAX or form)."""
    device = db.get_or_404(Device, device_id)
    new_trust = request.form.get("trust_status") or request.json.get("trust_status")  # type: ignore[union-attr]
    if new_trust not in (TrustStatus.TRUSTED, TrustStatus.UNKNOWN, TrustStatus.UNTRUSTED):
        return jsonify({"error": "Invalid trust status"}), 400

    old_trust = device.trust_status
    device.trust_status = new_trust
    db.session.add(DeviceEvent(
        device_id=device.id,
        event_type=EventType.TRUST_CHANGED,
        description=f"Trust changed: {old_trust} → {new_trust}",
        timestamp=utcnow(),
    ))
    db.session.commit()
    return jsonify({"ok": True, "trust_status": new_trust})
