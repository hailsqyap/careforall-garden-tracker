from collections import Counter
from datetime import timedelta

from django.db.models import Sum
from django.shortcuts import render
from django.utils import timezone

from gardens.models import Barangay, GardenSite, HarvestLog, ParticipationLog, PlantingLog, SimpleIssue
from gardens.permissions import barangay_required, lgu_required, staff_required
from gardens.status import STATUS_INACTIVE, compute_garden_status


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
    today = timezone.localdate()
    barangays = Barangay.objects.filter(lgu=request.user.lgu)
    garden_sites = GardenSite.objects.filter(barangay__in=barangays)

    status_by_garden = {g.pk: compute_garden_status(g, today=today) for g in garden_sites}
    status_counts = Counter(status_by_garden.values())

    barangays_with_active_garden = barangays.filter(garden_sites__status=GardenSite.STATUS_ACTIVE).distinct().count()

    harvest_logs = HarvestLog.objects.filter(garden_site__in=garden_sites)
    harvest_90d_qs = (
        harvest_logs.filter(harvest_date__gte=today - timedelta(days=90))
        .values("crop_name").annotate(total=Sum("quantity_kg")).order_by("-total")
    )
    max_total = max((c["total"] for c in harvest_90d_qs), default=0)
    harvest_by_crop = [
        {"crop_name": c["crop_name"], "total": c["total"], "percent": int((c["total"] / max_total) * 100) if max_total else 0}
        for c in harvest_90d_qs
    ]

    inactive_barangays = [
        b for b in barangays if all(status_by_garden[g.pk] == STATUS_INACTIVE for g in b.garden_sites.all())
    ]

    context = {
        "barangays_with_active_garden": barangays_with_active_garden,
        "total_garden_sites": garden_sites.count(),
        "status_counts": status_counts,
        "harvest_by_crop": harvest_by_crop,
        "inactive_barangays": inactive_barangays,
    }
    return render(request, "gardens/dashboard_lgu.html", context)


@staff_required
def dashboard_staff(request):
    today = timezone.localdate()
    garden_sites = GardenSite.objects.all()
    barangays = Barangay.objects.all()

    status_by_garden = {g.pk: compute_garden_status(g, today=today) for g in garden_sites}
    status_counts = Counter(status_by_garden.values())

    total_harvest_kg = HarvestLog.objects.aggregate(total=Sum("quantity_kg"))["total"] or 0
    total_log_count = (
        PlantingLog.objects.count() + HarvestLog.objects.count()
        + ParticipationLog.objects.count() + SimpleIssue.objects.count()
    )

    inactive_barangays = [
        b for b in barangays if all(status_by_garden[g.pk] == STATUS_INACTIVE for g in b.garden_sites.all())
    ]

    context = {
        "total_barangays": barangays.count(),
        "total_garden_sites": garden_sites.count(),
        "status_counts": status_counts,
        "total_harvest_kg": total_harvest_kg,
        "total_log_count": total_log_count,
        "inactive_barangays": inactive_barangays,
    }
    return render(request, "gardens/dashboard_staff.html", context)
