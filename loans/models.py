from django.db import models
from django.utils import timezone
from .constants import (
    GENRE_CHOICES,
    GENRE_LABELS,
    STATUS_CHOICES,
    STATUS_LABELS,
)

class Loan(models.Model):
    """Кітапханадағы кітап берілімі туралы жазба."""
    book_code = models.CharField("Кітап коды", max_length=50)
    reader_code = models.CharField("Оқырман коды", max_length=50)
    genre = models.CharField("Жанр", max_length=20, choices=GENRE_CHOICES)
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES)
    issued_at = models.DateTimeField("Берілген уақыты", db_index=True)
    days = models.IntegerField("Мерзімі (күн)", default=14)
    fine = models.IntegerField("Айыппұл (тг)", default=0)
    is_reviewed = models.BooleanField("Қаралды", default=False)

    class Meta:
        ordering = ["-issued_at"]
        verbose_name = "кітап берілімі"
        verbose_name_plural = "кітап берілімдері"

    def __str__(self):
        local = timezone.localtime(self.issued_at)
        return f"{local:%d.%m.%Y %H:%M} | {self.book_code} | {self.status}"

    @property
    def genre_label(self):
        return GENRE_LABELS.get(self.genre, self.genre)

    @property
    def status_label(self):
        return STATUS_LABELS.get(self.status, self.status)

    def is_night(self):
        local_hour = timezone.localtime(self.issued_at).hour
        return local_hour >= 22 or local_hour < 6