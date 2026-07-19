from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from gardens.forms import GardenSiteForm
from gardens.models import GardenSite, SimpleIssue, User
from gardens.permissions import barangay_required
from gardens.status import compute_garden_status


@barangay_required
def garden_list(request):
    gardens = GardenSite.objects.filter(barangay=request.user.barangay).order_by("name")
    gardens_with_status = [(g, compute_garden_status(g)) for g in gardens]
    return render(request, "gardens/garden_list.html", {"gardens_with_status": gardens_with_status})


@barangay_required
def garden_new(request):
    if request.method == "POST":
        form = GardenSiteForm(request.POST)
        if form.is_valid():
            garden = form.save(commit=False)
            garden.barangay = request.user.barangay
            garden.save()
            messages.success(request, f'"{garden.name}" was added.')
            return redirect("garden_detail", pk=garden.pk)
    else:
        form = GardenSiteForm()
    return render(request, "gardens/garden_form.html", {"form": form})


@login_required
def garden_detail(request, pk):
    if request.user.role == User.ROLE_BARANGAY:
        garden = get_object_or_404(GardenSite, pk=pk, barangay=request.user.barangay)
    elif request.user.role == User.ROLE_LGU:
        garden = get_object_or_404(GardenSite, pk=pk, barangay__lgu=request.user.lgu)
    else:
        garden = get_object_or_404(GardenSite, pk=pk)

    context = {
        "garden": garden,
        "computed_status": compute_garden_status(garden),
        "planting_logs": garden.planting_logs.order_by("-date_planted")[:5],
        "harvest_logs": garden.harvest_logs.order_by("-harvest_date")[:5],
        "participation_logs": garden.participation_logs.order_by("-date")[:5],
        "open_issues": garden.issues.filter(status=SimpleIssue.STATUS_OPEN).order_by("-date"),
        # Log-creation buttons are Garden Lead-only: staff manage barangay/garden
        # *setup* (Task 17) but not day-to-day logging, and the log-creation
        # views (Tasks 8–11) are gated to role=barangay only — showing these
        # buttons to staff would 403 when clicked.
        "can_edit": request.user.role == User.ROLE_BARANGAY,
    }
    return render(request, "gardens/garden_detail.html", context)
