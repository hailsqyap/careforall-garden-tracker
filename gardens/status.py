from datetime import timedelta

from django.utils import timezone

NEW_GARDEN_WINDOW_DAYS = 14
THRIVING_WINDOW_DAYS = 30
AT_RISK_WINDOW_DAYS = 60

STATUS_THRIVING = "thriving"
STATUS_AT_RISK = "at_risk"
STATUS_INACTIVE = "inactive"
STATUS_NEW = "new"


def compute_garden_status(garden_site, today=None):
    """Returns one of STATUS_THRIVING, STATUS_AT_RISK, STATUS_INACTIVE, STATUS_NEW."""
    today = today or timezone.localdate()

    has_any_log_ever = (
        garden_site.planting_logs.exists()
        or garden_site.harvest_logs.exists()
        or garden_site.participation_logs.exists()
        or garden_site.issues.exists()
    )
    if not has_any_log_ever:
        created_date = timezone.localtime(garden_site.created_at).date()
        if created_date >= today - timedelta(days=NEW_GARDEN_WINDOW_DAYS):
            return STATUS_NEW
        return STATUS_INACTIVE

    has_recent_planting_or_harvest = (
        garden_site.planting_logs.filter(date_planted__gte=today - timedelta(days=THRIVING_WINDOW_DAYS)).exists()
        or garden_site.harvest_logs.filter(harvest_date__gte=today - timedelta(days=THRIVING_WINDOW_DAYS)).exists()
    )
    if has_recent_planting_or_harvest:
        return STATUS_THRIVING

    has_any_recent_log = (
        garden_site.planting_logs.filter(date_planted__gte=today - timedelta(days=AT_RISK_WINDOW_DAYS)).exists()
        or garden_site.harvest_logs.filter(harvest_date__gte=today - timedelta(days=AT_RISK_WINDOW_DAYS)).exists()
        or garden_site.participation_logs.filter(date__gte=today - timedelta(days=AT_RISK_WINDOW_DAYS)).exists()
        or garden_site.issues.filter(date__gte=today - timedelta(days=AT_RISK_WINDOW_DAYS)).exists()
    )
    if has_any_recent_log:
        return STATUS_AT_RISK

    return STATUS_INACTIVE
