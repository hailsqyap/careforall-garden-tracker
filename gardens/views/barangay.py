from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from gardens.forms import BarangayProfileForm
from gardens.models import Barangay
from gardens.permissions import barangay_required, lgu_required
from gardens.status import compute_garden_status


@barangay_required
def barangay_profile(request):
    barangay = request.user.barangay
    if request.method == "POST":
        form = BarangayProfileForm(request.POST, instance=barangay)
        if form.is_valid():
            form.save()
            messages.success(request, "Barangay profile updated.")
            return redirect("barangay_profile")
    else:
        form = BarangayProfileForm(instance=barangay)
    return render(request, "gardens/barangay_profile.html", {"form": form, "barangay": barangay})


@lgu_required
def lgu_barangay_list(request):
    barangays = Barangay.objects.filter(lgu=request.user.lgu).order_by("name")
    return render(request, "gardens/lgu_barangay_list.html", {"barangays": barangays})


@lgu_required
def lgu_barangay_detail(request, pk):
    barangay = get_object_or_404(Barangay, pk=pk, lgu=request.user.lgu)
    gardens = barangay.garden_sites.order_by("name")
    gardens_with_status = [(g, compute_garden_status(g)) for g in gardens]
    return render(
        request, "gardens/lgu_barangay_detail.html", {"barangay": barangay, "gardens_with_status": gardens_with_status}
    )
