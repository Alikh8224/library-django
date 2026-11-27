from datetime import datetime

# Бұл біздің уақытша деректер базасы (тізім ішіндегі сөздіктер)
LOANS = [
    {"pk": 1, "book_code": "B001", "reader_code": "R101", "genre": "Роман",
     "status": "Берілді", "issued_at": datetime(2026, 11, 1, 10, 0, 0), "days": 14, "fine": 0},

    {"pk": 2, "book_code": "B002", "reader_code": "R102", "genre": "Фантастика",
     "status": "Кешіктірілді", "issued_at": datetime(2026, 10, 20, 15, 30, 0), "days": 14, "fine": 500},

    {"pk": 3, "book_code": "B003", "reader_code": "R103", "genre": "Тарих",
     "status": "Қайтарылды", "issued_at": datetime(2026, 11, 5, 11, 15, 0), "days": 7, "fine": 0},
]