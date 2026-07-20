from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from gardens.models import User

_DASHBOARD_URL_NAMES = {
    User.ROLE_BARANGAY: "dashboard_barangay",
    User.ROLE_LGU: "dashboard_lgu",
    User.ROLE_STAFF: "dashboard_staff",
}

_NO_ROLE_MESSAGE = "This account has no valid role assigned. Please contact CareforAll staff."


def login_view(request):
    error = None
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            dashboard_url_name = _DASHBOARD_URL_NAMES.get(user.role)
            if dashboard_url_name is None:
                messages.error(request, _NO_ROLE_MESSAGE)
                return redirect("login")
            return redirect(dashboard_url_name)
        error = "Incorrect username or password."
    return render(request, "gardens/login.html", {"error": error})


@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("login")
    return redirect("root")


def root_view(request):
    if not request.user.is_authenticated:
        return redirect("login")
    dashboard_url_name = _DASHBOARD_URL_NAMES.get(request.user.role)
    if dashboard_url_name is None:
        messages.error(request, _NO_ROLE_MESSAGE)
        return redirect("login")
    return redirect(dashboard_url_name)
