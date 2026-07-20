from collections import Counter
from datetime import timedelta

from django.db.models import Sum
from django.shortcuts import render
from django.utils import timezone

from gardens.models import GardenSite, HarvestLog, ParticipationLog
from gardens.permissions import barangay_required, lgu_required, staff_required
from gardens.status import compute_garden_status


@barangay_required
def dashboard_barangay(request):
    today = timezone.localdate()
    garden_sites = GardenSite.objects.filter(barangay=request.user.barangay)

    status_counts = Counter(compute_garden_status(g, today=today) for g in garden_sites)

    harvest_logs = HarvestLog.objects.filter(garden_site__in=garden_sites)
    harvest_30d = harvest_logs.filter(harvest_date__gte=today - timedelta(days=30)).aggregate(total=Sum("quantity_kg"))["total"] or 0
    harvest_90d = harvest_logs.filter(harvest_date__gte=today - timedelta(days=90)).aggregate(total=Sum("quantity_kg"))["total"] or 0

    top_crops_qs = harvest_logs.values("crop_name").annotate(total=Sum("quantity_kg")).order_by("-total")[:3]
    max_total = max((c["total"] for c in top_crops_qs), default=0)
    top_crops = [
        {"crop_name": c["crop_name"], "total": c["total"], "percent": int((c["total"] / max_total) * 100) if max_total else 0}
        for c in top_crops_qs
    ]

    participation_30d = ParticipationLog.objects.filter(
        garden_site__in=garden_sites, date__gte=today - timedelta(days=30)
    ).count()

    context = {
        "active_garden_count": garden_sites.filter(status=GardenSite.STATUS_ACTIVE).count(),
        "status_counts": status_counts,
        "harvest_30d": harvest_30d,
        "harvest_90d": harvest_90d,
        "top_crops": top_crops,
        "participation_30d": participation_30d,
    }
    return render(request, "gardens/dashboard_barangay.html", context)


@lgu_required
def dashboard_lgu(request):
    return render(request, "gardens/dashboard_lgu.html", {})


@staff_required
def dashboard_staff(request):
    return render(request, "gardens/dashboard_staff.html", {})
