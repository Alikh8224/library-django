import csv
from django.contrib import admin
from django.http import HttpResponse
from django.utils.html import format_html
from .models import Loan

STATUS_COLORS = {
    "ISSUED": "#2c7a3f",
    "OVERDUE": "#b3261e",
    "RETURNED": "#a66b00",
}

@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = (
        "issued_at",
        "book_code",
        "reader_code",
        "genre",
        "status_badge",
        "fine",
        "is_reviewed",
    )
    list_display_links = ("issued_at", "book_code")
    ordering = ("-issued_at",)

    list_filter = ("status", "genre", "is_reviewed")
    search_fields = ("book_code", "reader_code", "genre")
    date_hierarchy = "issued_at"
    list_editable = ("is_reviewed",)
    list_per_page = 25

    readonly_fields = ("book_code", "reader_code", "genre", "status", "issued_at", "days", "fine")

    fieldsets = (
        ("Кітапхана жазбасы", {
            "fields": ("book_code", "reader_code", "genre", "status", "issued_at", "days", "fine")
        }),
        ("Тексеру (Қарау)", {
            "fields": ("is_reviewed",)
        }),
    )

    actions = ["mark_reviewed", "mark_unreviewed", "export_csv"]

    def has_add_permission(self, request):
        return False

    @admin.display(description="Статус")
    def status_badge(self, obj):
        return format_html(
            '<b style="color:{}">{}</b>',
            STATUS_COLORS.get(obj.status, "#333"),
            obj.status_label,
        )

    @admin.action(description="Таңдалған жазбаларды «қаралды» деп белгілеу")
    def mark_reviewed(self, request, queryset):
        updated = queryset.update(is_reviewed=True)
        self.message_user(request, f"{updated} жазба «қаралды» деп белгіленді.")

    @admin.action(description="Таңдалған жазбалардан «қаралды» белгісін алу")
    def mark_unreviewed(self, request, queryset):
        updated = queryset.update(is_reviewed=False)
        self.message_user(request, f"{updated} жазбадан белгі алынды.")

    @admin.action(description="Таңдалған жазбаларды CSV-ға экспорттау")
    def export_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="loans_export.csv"'
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(["Кітап коды", "Оқырман", "Жанр", "Статус", "Уақыты", "Күн", "Айыппұл", "Қаралды"])

        def clean_cell(val):
            s = str(val)
            if s.startswith(("=", "+", "-", "@")):
                return "'" + s
            return s

        for obj in queryset:
            writer.writerow([
                clean_cell(obj.book_code),
                clean_cell(obj.reader_code),
                clean_cell(obj.genre_label),
                clean_cell(obj.status_label),
                clean_cell(obj.issued_at.strftime("%Y-%m-%d %H:%M")),
                clean_cell(obj.days),
                clean_cell(obj.fine),
                clean_cell("Иә" if obj.is_reviewed else "Жоқ"),
            ])
        return response