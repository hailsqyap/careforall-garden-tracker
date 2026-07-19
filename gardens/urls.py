from django.urls import path

from gardens.views import auth, dashboards, garden

urlpatterns = [
    path("", auth.root_view, name="root"),
    path("login/", auth.login_view, name="login"),
    path("logout/", auth.logout_view, name="logout"),
    path("dashboard/barangay/", dashboards.dashboard_barangay, name="dashboard_barangay"),
    path("dashboard/lgu/", dashboards.dashboard_lgu, name="dashboard_lgu"),
    path("dashboard/staff/", dashboards.dashboard_staff, name="dashboard_staff"),
    path("gardens/", garden.garden_list, name="garden_list"),
    path("gardens/new/", garden.garden_new, name="garden_new"),
    path("gardens/<int:pk>/", garden.garden_detail, name="garden_detail"),
]
