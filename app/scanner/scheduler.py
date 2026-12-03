"""
app/scanner/scheduler.py – optional APScheduler-based auto-scan.
"""
import logging

logger = logging.getLogger(__name__)

_scheduler = None


def start_scheduler(app) -> None:
    """Start APScheduler if SCAN_SCHEDULE_INTERVAL > 0."""
    global _scheduler
    interval = app.config.get("SCAN_SCHEDULE_INTERVAL", 0)
    if not interval:
        return

    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.interval import IntervalTrigger
        from app.scanner.scan_service import trigger_scan

        _scheduler = BackgroundScheduler(daemon=True)
        _scheduler.add_job(
            func=trigger_scan,
            trigger=IntervalTrigger(seconds=int(interval)),
            args=[app],
            id="auto_scan",
            replace_existing=True,
        )
        _scheduler.start()
        logger.info("Auto-scan scheduler started (interval=%ds).", interval)
    except ImportError:
        logger.warning("APScheduler not installed; auto-scan disabled.")
    except Exception as exc:
        logger.error("Scheduler start failed: %s", exc)
