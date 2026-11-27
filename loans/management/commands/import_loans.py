"""CSV файлынан кітап берілімдерін базаға жүктеу.
Мысал: python manage.py import_loans data/loans.csv --clear
"""
import csv
from datetime import datetime
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from loans.constants import GENRE_LABELS, STATUS_LABELS
from loans.models import Loan

class Command(BaseCommand):
    help = "CSV файлынан кітапхана деректерін базаға жүктейді"

    def add_arguments(self, parser):
        parser.add_argument("csv_path", help="CSV файлының жолы")
        parser.add_argument("--clear", action="store_true",
                            help="Жүктеуден бұрын бар жазбаларды өшіру")

    def handle(self, *args, **options):
        if options["clear"]:
            deleted, _ = Loan.objects.all().delete()
            self.stdout.write(f"Өшірілді: {deleted}")

        loans = []
        try:
            with open(options["csv_path"], newline="", encoding="utf-8-sig") as f:
                for line_no, row in enumerate(csv.DictReader(f), start=2):
                    if row["genre"] not in GENRE_LABELS or row["status"] not in STATUS_LABELS:
                        self.stderr.write(f"{line_no}-жол өткізілді: белгісіз жанр немесе статус")
                        continue
                    naive = datetime.strptime(row["issued_at"], "%Y-%m-%d %H:%M:%S")
                    loans.append(Loan(
                        book_code=row["book_code"],
                        reader_code=row["reader_code"],
                        genre=row["genre"],
                        status=row["status"],
                        issued_at=timezone.make_aware(naive),
                        days=int(row["days"]),
                        fine=int(row["fine"]),
                    ))
        except FileNotFoundError as exc:
            raise CommandError(f"Файл табылмады: {options['csv_path']}") from exc
        except (KeyError, ValueError) as exc:
            raise CommandError(f"CSV форматы қате: {exc}") from exc

        Loan.objects.bulk_create(loans, batch_size=500)
        self.stdout.write(self.style.SUCCESS(f"Жүктелді: {len(loans)} жазба"))