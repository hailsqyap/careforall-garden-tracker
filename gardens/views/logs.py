from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from gardens.forms import HarvestLogForm, ParticipationLogForm, PlantingLogForm, SimpleIssueForm
from gardens.models import GardenSite
from gardens.permissions import barangay_required


def _create_log(request, garden_pk, form_class, initial, message_fn, title):
    garden = get_object_or_404(GardenSite, pk=garden_pk, barangay=request.user.barangay)
    if request.method == "POST":
        form = form_class(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            log.garden_site = garden
            log.save()
            messages.success(request, message_fn(log))
            return redirect("garden_detail", pk=garden.pk)
    else:
        form = form_class(initial=initial)
    return render(request, "gardens/log_form.html", {"form": form, "garden": garden, "title": title})


@barangay_required
def planting_new(request, garden_pk):
    return _create_log(
        request,
        garden_pk,
        PlantingLogForm,
        initial={"date_planted": timezone.localdate()},
        message_fn=lambda log: f"Logged planting: {log.crop_name}.",
        title="Log a planting",
    )


@barangay_required
def harvest_new(request, garden_pk):
    return _create_log(
        request,
        garden_pk,
        HarvestLogForm,
        initial={"harvest_date": timezone.localdate()},
        message_fn=lambda log: f"Logged harvest: {log.crop_name}.",
        title="Log a harvest",
    )


@barangay_required
def participation_new(request, garden_pk):
    return _create_log(
        request,
        garden_pk,
        ParticipationLogForm,
        initial={"date": timezone.localdate()},
        message_fn=lambda log: "Logged activity.",
        title="Log activity",
    )


@barangay_required
def issue_new(request, garden_pk):
    return _create_log(
        request,
        garden_pk,
        SimpleIssueForm,
        initial={"date": timezone.localdate()},
        message_fn=lambda log: "Problem reported.",
        title="Report a problem",
    )
