from django.urls import path

from gardens.views import auth, dashboards

urlpatterns = [
    path("", auth.root_view, name="root"),
    path("login/", auth.login_view, name="login"),
    path("logout/", auth.logout_view, name="logout"),
    path("dashboard/barangay/", dashboards.dashboard_barangay, name="dashboard_barangay"),
    path("dashboard/lgu/", dashboards.dashboard_lgu, name="dashboard_lgu"),
    path("dashboard/staff/", dashboards.dashboard_staff, name="dashboard_staff"),
]
