"""Кітапхана жанрлары мен берілім статустары (Django-ға тәуелсіз)."""

GENRE_LABELS = {
    "ROMAN": "Роман",
    "FANTASY": "Фантастика",
    "HISTORY": "Тарих",
    "DETECTIVE": "Детектив",
    "SCIENCE": "Ғылым",
}

STATUS_LABELS = {
    "ISSUED": "Берілді",
    "OVERDUE": "Кешіктірілді",
    "RETURNED": "Қайтарылды",
}

GENRES = list(GENRE_LABELS)
STATUSES = list(STATUS_LABELS)

# Django моделінің choices параметріне арналған (код, атау) жұптары
GENRE_CHOICES = list(GENRE_LABELS.items())
STATUS_CHOICES = list(STATUS_LABELS.items())