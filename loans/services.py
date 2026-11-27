"""Django ORM мен Pandas арасындағы көпір (15-лаб Орта деңгей: қайталанған жүктеуден қорғаныс)."""
import pandas as pd
from django.conf import settings
from .models import Loan

FIELDS = ["id", "book_code", "reader_code", "genre", "status",
          "issued_at", "days", "fine", "is_reviewed"]

def get_loans_dataframe(queryset=None):
    """QuerySet-ті DataFrame-ге айналдырады."""
    qs = Loan.objects.all() if queryset is None else queryset
    df = pd.DataFrame(list(qs.values(*FIELDS)), columns=FIELDS)
    if not df.empty:
        df["issued_at"] = pd.to_datetime(df["issued_at"], utc=True).dt.tz_convert(
            settings.TIME_ZONE
        )
    return df

def import_loans_df(df):
    """Таза DataFrame-ді базаға жазады, бұрыннан бар жазбаларды өткізіп жібереді.
    Қайтарады: (сақталған_саны, базада_бар_саны).
    """
    if df.empty:
        return 0, 0

    existing_keys = set(
        Loan.objects.values_list("book_code", "reader_code", "issued_at")
    )

    loans = []
    already_in_db = 0

    for row in df.itertuples(index=False):
        dt = row.issued_at.to_pydatetime()
        key = (row.book_code, row.reader_code, dt)
        if key in existing_keys:
            already_in_db += 1
            continue
        existing_keys.add(key)
        loans.append(
            Loan(
                book_code=row.book_code,
                reader_code=row.reader_code,
                genre=row.genre,
                status=row.status,
                issued_at=dt,
                days=int(row.days),
                fine=int(row.fine),
            )
        )

    Loan.objects.bulk_create(loans, batch_size=500)
    return len(loans), already_in_db