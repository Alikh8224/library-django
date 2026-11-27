import pandas as pd
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone
from loans import cleaning
from loans.models import Loan

class CleaningTests(SimpleTestCase):
    def test_valid_and_invalid_rows(self):
        raw = pd.DataFrame({
            "book_code": ["B1", "B2", "B3", "B1"],
            "reader_code": ["R1", "R2", "R3", "R1"],
            "genre": ["roman", "UNKNOWN_GENRE", "HISTORY", "ROMAN"],
            "status": ["ISSUED", "ISSUED", "OVERDUE", "ISSUED"],
            "issued_at": ["2026-10-05 10:00:00", "2026-10-05 10:05:00", "қате уақыт", "2026-10-05 10:00:00"],
            "days": ["14", "14", "7", "14"],
            "fine": ["0", "0", "500", "0"],
        })
        clean, report = cleaning.clean_loans_df(raw)
        self.assertEqual(report["total"], 4)
        self.assertEqual(report["invalid_time"], 1)
        self.assertEqual(report["invalid_genre"], 1)
        self.assertEqual(report["duplicates"], 1)
        self.assertEqual(report["valid"], 1)

class UploadAndExportTests(TestCase):
    CSV = (
        "book_code,reader_code,genre,status,issued_at,days,fine\n"
        "B10,R10,ROMAN,ISSUED,2026-10-05 10:00:00,14,0\n"
        "B11,R11,BAD_GENRE,ISSUED,2026-10-05 11:00:00,14,0\n"
    )

    def setUp(self):
        self.user = get_user_model().objects.create_superuser("admin", "a@example.com", "pass12345-test")

    def test_requires_login(self):
        response = self.client.get(reverse("upload"))
        self.assertEqual(response.status_code, 302)

    def test_duplicate_upload_prevented(self):
        """15-лаб Орта деңгей: сол файлды екінші рет жүктегенде 0 қосылатынын дәлелдеу."""
        self.client.force_login(self.user)
        f1 = SimpleUploadedFile("loans.csv", self.CSV.encode("utf-8"), content_type="text/csv")
        self.client.post(reverse("upload"), {"csv_file": f1})
        self.assertEqual(Loan.objects.count(), 1)

        f2 = SimpleUploadedFile("loans.csv", self.CSV.encode("utf-8"), content_type="text/csv")
        res2 = self.client.post(reverse("upload"), {"csv_file": f2})
        self.assertEqual(Loan.objects.count(), 1)
        self.assertEqual(res2.context["report"]["saved"], 0)
        self.assertEqual(res2.context["report"]["already_in_db"], 1)

    def test_export_csv_and_injection_protection(self):
        """15-лаб Күрделі деңгей: сүзгіленген экспорт және CSV-injection қорғанысы."""
        Loan.objects.create(
            book_code="=CMD|' /C calc'!A0",
            reader_code="R99",
            genre="ROMAN",
            status="OVERDUE",
            issued_at=timezone.now(),
            days=10,
            fine=500,
        )
        Loan.objects.create(
            book_code="B20",
            reader_code="R20",
            genre="HISTORY",
            status="ISSUED",
            issued_at=timezone.now(),
            days=14,
            fine=0,
        )
        response = self.client.get(reverse("export_loans") + "?status=OVERDUE")
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")
        self.assertIn("'=CMD", content)
        self.assertNotIn("B20", content)