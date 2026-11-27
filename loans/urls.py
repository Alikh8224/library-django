from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="home"),
    path("about/", views.about, name="about"),
    path("loans/", views.loan_list, name="loan_list"),
    path("loans/<int:pk>/", views.loan_detail, name="loan_detail"),
    path("analytics/", views.analytics_page, name="analytics"),
    path("charts/", views.charts_page, name="charts"),
    path("upload/", views.upload, name="upload"),
    path("export/", views.export_loans, name="export_loans"),

    # 8-лаб жеке тапсырмалары
    path("health/", views.health, name="health"),
    path("version/", views.version_info, name="version"),
    path("time/", views.current_time, name="time"),

    # 9-лаб жеке тапсырмалары
    path("loans/overdue/", views.overdue_loans_view, name="overdue_loans"),
    path("reader/<str:reader_code>/", views.reader_loans_view, name="reader_loans"),
    path("stats/", views.stats_json, name="stats_json"),
]