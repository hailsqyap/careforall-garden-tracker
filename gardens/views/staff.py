from django.contrib import messages
from django.contrib.auth.forms import AdminPasswordChangeForm
from django.shortcuts import get_object_or_404, redirect, render

from gardens.forms import BarangayForm, GardenSiteForm, LGUForm, StaffUserCreationForm
from gardens.models import LGU, Barangay, User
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


@staff_required
def staff_barangay_gardens(request, pk):
    barangay = get_object_or_404(Barangay, pk=pk)
    if request.method == "POST":
        form = GardenSiteForm(request.POST)
        if form.is_valid():
            garden = form.save(commit=False)
            garden.barangay = barangay
            garden.save()
            messages.success(request, f'"{garden.name}" was added.')
            return redirect("staff_barangay_gardens", pk=barangay.pk)
    else:
        form = GardenSiteForm()
    gardens = barangay.garden_sites.order_by("name")
    return render(
        request, "gardens/staff_barangay_gardens.html", {"barangay": barangay, "gardens": gardens, "form": form}
    )


@staff_required
def staff_user_list(request):
    users = User.objects.order_by("username")
    return render(request, "gardens/staff_user_list.html", {"users": users})


@staff_required
def staff_user_new(request):
    if request.method == "POST":
        form = StaffUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'User "{user.username}" was created.')
            return redirect("staff_user_list")
    else:
        form = StaffUserCreationForm()
    return render(request, "gardens/staff_user_form.html", {"form": form})


@staff_required
def staff_user_reset_password(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        form = AdminPasswordChangeForm(target_user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f'Password reset for "{target_user.username}".')
            return redirect("staff_user_list")
    else:
        form = AdminPasswordChangeForm(target_user)
    return render(request, "gardens/staff_user_reset_password.html", {"form": form, "target_user": target_user})
