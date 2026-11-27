"""CSV деректерін Pandas арқылы тазарту және тексеру."""
import pandas as pd
from .constants import GENRES, STATUSES

REQUIRED_COLUMNS = ["book_code", "reader_code", "genre", "status", "issued_at", "days", "fine"]
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

def clean_loans_df(raw, tz="Asia/Almaty"):
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError("CSV файлында міндетті бағандар жоқ: " + ", ".join(missing))

    df = raw[REQUIRED_COLUMNS].copy()
    for col in REQUIRED_COLUMNS:
        df[col] = df[col].fillna("").astype(str).str.strip()

    df["genre"] = df["genre"].str.upper()
    df["status"] = df["status"].str.upper()
    report = {"total": len(df)}

    # 1. Уақытты тексеру
    ts = pd.to_datetime(df["issued_at"], format=TIME_FORMAT, errors="coerce")
    ts = ts.dt.tz_localize(tz, ambiguous="NaT", nonexistent="NaT")
    bad_ts = ts.isna()
    report["invalid_time"] = int(bad_ts.sum())
    df = df.assign(issued_at=ts)[~bad_ts].copy()

    # 2. Жанр мен статусты тексеру
    ok_genre = df["genre"].isin(GENRES)
    report["invalid_genre"] = int((~ok_genre).sum())
    df = df[ok_genre].copy()

    ok_status = df["status"].isin(STATUSES)
    report["invalid_status"] = int((~ok_status).sum())
    df = df[ok_status].copy()

    # 3. Сандық өрістерді (days, fine) тексеру
    days_num = pd.to_numeric(df["days"], errors="coerce")
    fine_num = pd.to_numeric(df["fine"], errors="coerce")
    bad_num = days_num.isna() | fine_num.isna()
    report["invalid_numbers"] = int(bad_num.sum())
    df = df.assign(days=days_num, fine=fine_num)[~bad_num].copy()

    # 4. Қайталанатын жолдарды өшіру
    before = len(df)
    df = df.drop_duplicates(subset=["book_code", "reader_code", "issued_at"])
    report["duplicates"] = before - len(df)

    df = df.reset_index(drop=True)
    report["valid"] = len(df)
    report["skipped"] = report["total"] - report["valid"]
    return df, report