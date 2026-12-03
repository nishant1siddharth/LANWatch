"""
app/alerts/service.py – shared alert helper functions.
"""
from app.extensions import db
from app.models import Alert


def unread_alert_count() -> int:
    """Return number of unread alerts (used in nav badge)."""
    return Alert.query.filter_by(is_read=False).count()
