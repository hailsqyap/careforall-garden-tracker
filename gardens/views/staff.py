from django.contrib import messages
from django.shortcuts import redirect, render

from gardens.forms import BarangayForm, LGUForm
from gardens.models import LGU, Barangay
from gardens.permissions import staff_required


@staff_required
def staff_lgu_list(request):
    if request.method == "POST":
        form = LGUForm(request.POST)
        if form.is_valid():
            lgu = form.save()
            messages.success(request, f'"{lgu.name}" was added.')
            return redirect("staff_lgu_list")
    else:
        form = LGUForm()
    lgus = LGU.objects.order_by("name")
    return render(request, "gardens/staff_lgu_list.html", {"lgus": lgus, "form": form})


@staff_required
def staff_barangay_list(request):
    barangays = Barangay.objects.select_related("lgu").order_by("name")
    return render(request, "gardens/staff_barangay_list.html", {"barangays": barangays})


@staff_required
def staff_barangay_new(request):
    if request.method == "POST":
        form = BarangayForm(request.POST)
        if form.is_valid():
            barangay = form.save()
            messages.success(request, f'"{barangay.name}" was added.')
            return redirect("staff_barangay_list")
    else:
        form = BarangayForm()
    return render(request, "gardens/staff_barangay_form.html", {"form": form})
