import csv
import io
import sys
import time
from datetime import datetime
import django
import pandas as pd
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from . import analytics, charts, cleaning, services
from .constants import GENRE_LABELS, STATUS_LABELS
from .forms import UploadForm
from .models import Loan

def chart_paths(files):
    return {key: f"loans/charts/{name}" for key, name in files.items()}

def _filtered_loans(request):
    """Сүзгі, іздеу және сұрыптау қолданылған QuerySet қайтарады (loan_list және export_loans үшін)."""
    loans = Loan.objects.all()
    status = request.GET.get("status", "")
    genre = request.GET.get("genre", "")
    q = request.GET.get("q", "").strip()

    if status in STATUS_LABELS:
        loans = loans.filter(status=status)
    if genre in GENRE_LABELS:
        loans = loans.filter(genre=genre)
    if q:
        loans = loans.filter(Q(book_code__icontains=q) | Q(reader_code__icontains=q))

    date_str = request.GET.get("date", "").strip()
    if date_str:
        try:
            parsed_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            loans = loans.filter(issued_at__date=parsed_date)
        except ValueError:
            pass

    ordering = request.GET.get("ordering", "")
    allowed_orderings = ["issued_at", "-issued_at", "status", "fine", "-fine"]
    if ordering in allowed_orderings:
        loans = loans.order_by(ordering)

    filters_meta = {
        "status": status,
        "genre": genre,
        "q": q,
        "date": date_str,
        "ordering": ordering,
    }
    return loans, filters_meta

def index(request):
    loans = Loan.objects.all()
    df = services.get_loans_dataframe()
    files = charts.build_all(df, settings.CHARTS_DIR)
    total_fine = loans.aggregate(Sum("fine"))["fine__sum"] or 0
    context = {
        "total": loans.count(),
        "overdue": loans.filter(status="OVERDUE").count(),
        "total_fine": total_fine,
        "unique_readers": loans.order_by().values("reader_code").distinct().count(),
        "latest": loans[:5],
        "charts": chart_paths(files),
        "stamp": int(time.time()),
        "overdue_table": analytics.to_table(
            analytics.overdue_list(df).head(5),
            {"book_code": "Кітап", "reader_code": "Оқырман", "fine": "Айыппұл (тг)"},
        ),
    }
    return render(request, "loans/home.html", context)

def about(request):
    return render(request, "loans/about.html")

def loan_list(request):
    loans, selected = _filtered_loans(request)
    page_obj = Paginator(loans, 20).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)

    context = {
        "page_obj": page_obj,
        "statuses": list(STATUS_LABELS.items()),
        "genres": list(GENRE_LABELS.items()),
        "selected": selected,
        "querystring": params.urlencode(),
    }
    return render(request, "loans/loan_list.html", context)

def export_loans(request):
    """15-лаб КҮРДЕЛІ ДЕҢГЕЙ: Ағымдағы сүзгімен таңдалған берілімдерді CSV-ға экспорттау."""
    loans, _ = _filtered_loans(request)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="filtered_loans.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["book_code", "reader_code", "genre", "status", "issued_at", "days", "fine"])

    def clean_cell(val):
        s = str(val)
        if s.startswith(("=", "+", "-", "@")):
            return "'" + s
        return s

    for obj in loans:
        local_dt = timezone.localtime(obj.issued_at)
        writer.writerow([
            clean_cell(obj.book_code),
            clean_cell(obj.reader_code),
            clean_cell(obj.genre),
            clean_cell(obj.status),
            clean_cell(local_dt.strftime("%Y-%m-%d %H:%M:%S")),
            clean_cell(obj.days),
            clean_cell(obj.fine),
        ])
    return response

def loan_detail(request, pk):
    loan = get_object_or_404(Loan, pk=pk)
    return render(request, "loans/loan_detail.html", {"loan": loan})

def analytics_page(request):
    try:
        min_fine = max(0, min(int(request.GET.get("min_fine", 0)), 100000))
    except ValueError:
        min_fine = 0
    df = services.get_loans_dataframe()
    hour_df, night_total = analytics.by_hour(df)

    context = {
        "stats": analytics.summary(df),
        "min_fine": min_fine,
        "night_total": night_total,
        "genre_table": analytics.to_table(
            analytics.by_genre(df),
            {"label": "Жанр", "count": "Саны", "share": "Үлесі, %"},
        ),
        "status_table": analytics.to_table(
            analytics.by_status(df),
            {"label": "Статус", "count": "Саны", "share": "Үлесі, %"},
        ),
        "readers_table": analytics.to_table(
            analytics.top_readers(df),
            {"reader_code": "Оқырман коды", "books": "Кітап саны", "overdue_count": "Кешіккені",
             "total_fine": "Айыппұл (тг)"},
        ),
        "overdue_table": analytics.to_table(
            analytics.overdue_list(df, min_fine=min_fine),
            {"book_code": "Кітап", "reader_code": "Оқырман", "genre_label": "Жанр",
             "days": "Күн", "fine": "Айыппұл (тг)", "issued_str": "Уақыты"},
        ),
        "reader_overdue_table": analytics.to_table(
            analytics.by_reader_overdue(df),
            {"reader_code": "Оқырман коды", "overdue_count": "Кешіктіру саны", "total_fine": "Айыппұл (тг)"},
        ),
        "hour_table": analytics.to_table(
            hour_df[hour_df["count"] > 0],
            {"hour": "Сағат", "count": "Берілім саны", "period": "Уақыт кезеңі"},
        ),
        "window_table": analytics.to_table(
            analytics.suspicious_activity_window(df),
            {"reader_code": "Оқырман коды", "max_in_10min": "10 мин ішіндегі макс. жазба", "total_records": "Барлығы"},
        ),
    }
    return render(request, "loans/analytics.html", context)

def charts_page(request):
    days_raw = request.GET.get("days", "")
    days = int(days_raw) if days_raw in ("7", "14", "30") else None

    df = services.get_loans_dataframe()
    files = charts.build_all(df, settings.CHARTS_DIR, days=days)
    context = {
        "charts": chart_paths(files),
        "stamp": int(time.time()),
        "selected_days": days,
    }
    return render(request, "loans/charts.html", context)

@login_required
def upload(request):
    report = None
    if request.method == "POST":
        form = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded = form.cleaned_data["csv_file"]
            try:
                raw = pd.read_csv(
                    io.BytesIO(uploaded.read()),
                    dtype=str,
                    keep_default_na=False,
                    encoding="utf-8-sig",
                )
                clean, report = cleaning.clean_loans_df(raw, settings.TIME_ZONE)
            except ValueError as exc:
                form.add_error("csv_file", f"Файлды оқу мүмкін болмады: {exc}")
            else:
                saved, already_in_db = services.import_loans_df(clean)
                report["saved"] = saved
                report["already_in_db"] = already_in_db
                messages.success(
                    request,
                    f"{saved} жазба сақталды (базада бұрыннан бар: {already_in_db})."
                )
    else:
        form = UploadForm()
    return render(request, "loans/upload.html", {"form": form, "report": report})

def health(request):
    return HttpResponse("OK")

def version_info(request):
    return HttpResponse(f"<h1>Жүйе нұсқалары</h1><p><b>Python:</b> {sys.version}</p><p><b>Django:</b> {django.get_version()}</p>")

def current_time(request):
    now = timezone.localtime()
    return HttpResponse(f"<h1>Алматы уақыты</h1><p>{now:%d.%m.%Y %H:%M:%S}</p>")

def overdue_loans_view(request):
    overdue = Loan.objects.filter(status="OVERDUE")
    items = "".join(f"<li>{L.book_code} — Оқырман: {L.reader_code} (Айыппұл: {L.fine} тг)</li>" for L in overdue)
    return HttpResponse(f"<h1>Кешіктірілген кітаптар</h1><ul>{items}</ul>")

def reader_loans_view(request, reader_code):
    loans = Loan.objects.filter(reader_code=reader_code)
    if not loans.exists():
        raise Http404("Оқырман табылмады")
    items = "".join(f"<li>{L.book_code} ({L.genre_label}) — {L.status_label}</li>" for L in loans)
    return HttpResponse(f"<h1>Оқырман: {reader_code}</h1><ul>{items}</ul>")

def stats_json(request):
    data = {
        "ISSUED": Loan.objects.filter(status="ISSUED").count(),
        "OVERDUE": Loan.objects.filter(status="OVERDUE").count(),
        "RETURNED": Loan.objects.filter(status="RETURNED").count(),
    }
    return JsonResponse(data)