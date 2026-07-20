from django.contrib import messages
from django.shortcuts import redirect, render

from gardens.forms import BarangayProfileForm
from gardens.permissions import barangay_required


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
