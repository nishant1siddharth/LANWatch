"""
app/reports/routes.py – CSV and PDF report generation blueprint.
"""
import csv
import io
from datetime import datetime, timezone

from flask import Blueprint, Response, render_template, stream_with_context
from flask_login import login_required

from app.models import Alert, Device, Scan, ScanStatus, TrustStatus

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.route("/")
@login_required
def index():
    return render_template("reports/index.html")


# ── CSV exports ───────────────────────────────────────────────────────────────

@reports_bp.route("/csv/devices")
@login_required
def csv_devices():
    """Export device inventory as CSV."""
    devices = Device.query.order_by(Device.last_seen.desc()).all()

    def generate():
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "ID", "MAC", "IP", "Hostname", "Name", "Vendor", "Device Type",
            "Trust Status", "Status", "First Seen", "Last Seen", "Notes"
        ])
        yield output.getvalue()
        for d in devices:
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                d.id, d.mac, d.ip, d.hostname or "", d.name or "",
                d.vendor or "", d.device_type or "", d.trust_status,
                d.status,
                d.first_seen.strftime("%Y-%m-%d %H:%M:%S"),
                d.last_seen.strftime("%Y-%m-%d %H:%M:%S"),
                d.notes or "",
            ])
            yield output.getvalue()

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return Response(
        stream_with_context(generate()),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=lanwatch_devices_{ts}.csv"},
    )


@reports_bp.route("/csv/scans")
@login_required
def csv_scans():
    """Export scan history as CSV."""
    scans = Scan.query.order_by(Scan.started_at.desc()).all()

    def generate():
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "ID", "Subnet", "Started At", "Finished At", "Duration (s)",
            "Devices Found", "New Devices", "Status"
        ])
        yield output.getvalue()
        for s in scans:
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                s.id, s.subnet,
                s.started_at.strftime("%Y-%m-%d %H:%M:%S"),
                s.finished_at.strftime("%Y-%m-%d %H:%M:%S") if s.finished_at else "",
                f"{s.duration_seconds:.1f}" if s.duration_seconds else "",
                s.devices_found, s.new_devices, s.status,
            ])
            yield output.getvalue()

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return Response(
        stream_with_context(generate()),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=lanwatch_scans_{ts}.csv"},
    )


# ── PDF export ────────────────────────────────────────────────────────────────

@reports_bp.route("/pdf")
@login_required
def pdf_report():
    """Generate a full PDF report using ReportLab."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except ImportError:
        return "ReportLab is not installed. Run: pip install reportlab", 500

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title="LANWatch Network Report",
    )
    styles = getSampleStyleSheet()
    story = []

    # ── Title ────────────────────────────────────────────────────────────
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(Paragraph("LANWatch – Network Security Report", styles["h1"]))
    story.append(Paragraph(f"Generated: {ts}", styles["Normal"]))
    story.append(Spacer(1, 0.4 * cm))

    # ── Summary stats ────────────────────────────────────────────────────
    devices = Device.query.all()
    scans = Scan.query.filter_by(status=ScanStatus.COMPLETED).all()
    alerts = Alert.query.filter_by(is_resolved=False).all()

    summary_data = [
        ["Metric", "Value"],
        ["Total Devices", str(len(devices))],
        ["Online Devices", str(sum(1 for d in devices if d.status == "online"))],
        ["Offline Devices", str(sum(1 for d in devices if d.status == "offline"))],
        ["Trusted", str(sum(1 for d in devices if d.trust_status == TrustStatus.TRUSTED))],
        ["Unknown Trust", str(sum(1 for d in devices if d.trust_status == TrustStatus.UNKNOWN))],
        ["Untrusted", str(sum(1 for d in devices if d.trust_status == TrustStatus.UNTRUSTED))],
        ["Total Scans", str(len(scans))],
        ["Unresolved Alerts", str(len(alerts))],
    ]
    story.append(Paragraph("Summary", styles["h2"]))
    tbl = Table(summary_data, colWidths=[8 * cm, 6 * cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#3b82d4")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f8fa")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("PADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 0.6 * cm))

    # ── Device Inventory ─────────────────────────────────────────────────
    story.append(Paragraph("Device Inventory", styles["h2"]))
    inv_header = ["IP", "MAC", "Hostname", "Vendor", "Trust", "Status", "Last Seen"]
    inv_data = [inv_header]
    for d in sorted(devices, key=lambda x: x.ip):
        inv_data.append([
            d.ip, d.mac, d.hostname or "-", (d.vendor or "-")[:25],
            d.trust_status, d.status,
            d.last_seen.strftime("%Y-%m-%d %H:%M"),
        ])
    col_w = [2.8 * cm, 3.8 * cm, 3.5 * cm, 4 * cm, 2 * cm, 2 * cm, 3.4 * cm]
    inv_tbl = Table(inv_data, colWidths=col_w, repeatRows=1)
    inv_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f8fa")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e5e7eb")),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("PADDING", (0, 0), (-1, -1), 3),
        ("WORDWRAP", (0, 0), (-1, -1), True),
    ]))
    story.append(inv_tbl)
    story.append(Spacer(1, 0.6 * cm))

    # ── New / Untrusted devices highlight ────────────────────────────────
    new_or_untrusted = [
        d for d in devices
        if d.trust_status in (TrustStatus.UNKNOWN, TrustStatus.UNTRUSTED)
    ]
    if new_or_untrusted:
        story.append(Paragraph("⚠ Unknown / Untrusted Devices", styles["h2"]))
        warn_data = [["IP", "MAC", "Hostname", "Vendor", "Trust"]]
        for d in new_or_untrusted:
            warn_data.append([
                d.ip, d.mac, d.hostname or "-", (d.vendor or "-")[:25], d.trust_status
            ])
        warn_tbl = Table(warn_data, colWidths=[3 * cm, 4 * cm, 4 * cm, 4 * cm, 2.5 * cm])
        warn_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ef4444")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fef2f2")]),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#fca5a5")),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(warn_tbl)

    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        "LANWatch is for use on authorized networks only. "
        "Unauthorized network scanning may be illegal.",
        styles["Italic"],
    ))

    doc.build(story)
    buffer.seek(0)
    ts_file = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return Response(
        buffer.getvalue(),
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=lanwatch_report_{ts_file}.pdf"},
    )
