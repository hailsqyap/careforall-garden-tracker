from datetime import date

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from gardens.forms import PlantingLogForm
from gardens.models import GardenSite
from gardens.permissions import barangay_required


@barangay_required
def planting_new(request, garden_pk):
    garden = get_object_or_404(GardenSite, pk=garden_pk, barangay=request.user.barangay)
    if request.method == "POST":
        form = PlantingLogForm(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            log.garden_site = garden
            log.save()
            messages.success(request, f"Logged planting: {log.crop_name}.")
            return redirect("garden_detail", pk=garden.pk)
    else:
        form = PlantingLogForm(initial={"date_planted": date.today()})
    return render(request, "gardens/log_form.html", {"form": form, "garden": garden, "title": "Log a planting"})
