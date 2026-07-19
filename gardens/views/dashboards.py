from django.shortcuts import render

from gardens.permissions import barangay_required, lgu_required, staff_required


@barangay_required
def dashboard_barangay(request):
    return render(request, "gardens/dashboard_barangay.html", {})


@lgu_required
def dashboard_lgu(request):
    return render(request, "gardens/dashboard_lgu.html", {})


@staff_required
def dashboard_staff(request):
    return render(request, "gardens/dashboard_staff.html", {})
