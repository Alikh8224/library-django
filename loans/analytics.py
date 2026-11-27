"""Pandas арқылы кітапхана деректерін талдау (13-лаб + жеке тапсырмалар)."""
import pandas as pd
from .constants import GENRE_LABELS, STATUS_LABELS

def summary(df):
    """Басты көрсеткіштер (KPI)."""
    if df.empty:
        return {"total": 0, "overdue": 0, "total_fine": 0, "unique_readers": 0, "reviewed": 0}
    return {
        "total": int(len(df)),
        "overdue": int((df["status"] == "OVERDUE").sum()),
        "total_fine": int(df["fine"].sum()),
        "unique_readers": int(df["reader_code"].nunique()),
        "reviewed": int(df["is_reviewed"].astype(bool).sum()),
    }

def _count_by(df, column, labels):
    counts = df.groupby(column).size().reindex(list(labels), fill_value=0)
    out = counts.rename("count").rename_axis(column).reset_index()
    out["label"] = out[column].map(labels)
    total = int(out["count"].sum())
    out["share"] = (out["count"] / total * 100).round(1) if total else 0.0
    return out[[column, "label", "count", "share"]]

def by_genre(df):
    """Жанр бойынша берілім саны."""
    out = _count_by(df, "genre", GENRE_LABELS)
    return out.sort_values("count", ascending=False).reset_index(drop=True)

def by_status(df):
    """Статус бойынша саны."""
    return _count_by(df, "status", STATUS_LABELS)

def per_day(df):
    """Күн сайынғы берілімдер саны."""
    if df.empty:
        return pd.DataFrame({"date": [], "count": []})
    counts = df["issued_at"].dt.date.value_counts().sort_index()
    full = pd.date_range(counts.index.min(), counts.index.max(), freq="D").date
    counts = counts.reindex(full, fill_value=0)
    return pd.DataFrame({"date": full, "count": counts.to_numpy()})

def overdue_list(df, min_fine=0):
    """Кешіккендер тізімі."""
    columns = ["book_code", "reader_code", "genre_label", "days", "fine", "issued_str"]
    overdue = df[(df["status"] == "OVERDUE") & (df["fine"] >= min_fine)].copy()
    if overdue.empty:
        return pd.DataFrame(columns=columns)
    overdue["genre_label"] = overdue["genre"].map(GENRE_LABELS).fillna(overdue["genre"])
    overdue["issued_str"] = overdue["issued_at"].dt.strftime("%d.%m.%Y %H:%M")
    return overdue.sort_values("fine", ascending=False)[columns].reset_index(drop=True)

def top_readers(df, n=10):
    """Ең белсенді оқырмандар."""
    columns = ["reader_code", "books", "overdue_count", "total_fine"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    work = df.assign(is_overdue=df["status"].eq("OVERDUE"))
    out = (
        work.groupby("reader_code")
        .agg(
            books=("id", "size"),
            overdue_count=("is_overdue", "sum"),
            total_fine=("fine", "sum"),
        )
        .reset_index()
        .sort_values(["books", "total_fine"], ascending=False)
        .head(n)
        .reset_index(drop=True)
    )
    return out[columns]

# 13-ЛАБ БАЗАЛЫҚ ДЕҢГЕЙ: Әр оқырманның кешіктіру саны
def by_reader_overdue(df):
    """Әр оқырманның кешіктірген кітап саны (бос аттарды есептен шығарады)."""
    columns = ["reader_code", "overdue_count", "total_fine"]
    sub = df[(df["status"] == "OVERDUE") & (df["reader_code"].str.strip() != "")]
    if sub.empty:
        return pd.DataFrame(columns=columns)
    out = (
        sub.groupby("reader_code")
        .agg(overdue_count=("id", "size"), total_fine=("fine", "sum"))
        .reset_index()
        .sort_values("overdue_count", ascending=False)
        .reset_index(drop=True)
    )
    return out[columns]

# 13-ЛАБ ОРТА ДЕҢГЕЙ: Тәулік сағаты бойынша талдау және түнгі қосынды
def by_hour(df):
    """Тәулік сағаты (0-23) бойынша берілім саны және түнгі уақыт қосындысы."""
    if df.empty:
        return pd.DataFrame({"hour": [], "count": [], "period": []}), 0
    hours = df["issued_at"].dt.hour
    counts = hours.value_counts().reindex(range(24), fill_value=0)
    night_mask = (counts.index >= 22) | (counts.index < 6)
    night_total = int(counts[night_mask].sum())
    out = pd.DataFrame({
        "hour": [f"{h:02d}:00" for h in counts.index],
        "count": counts.to_numpy(),
        "period": ["🌙 Түнгі (22:00-06:00)" if (h >= 22 or h < 6) else "Күндізгі" for h in counts.index],
    })
    return out, night_total

# 13-ЛАБ КҮРДЕЛІ ДЕҢГЕЙ: 10 минуттық уақыт терезесімен (rolling) детектор
def suspicious_activity_window(df, window="10min", threshold=2):
    """Бір оқырманнан 10 минут ішінде threshold-тан кем емес жазба болса анықтайды."""
    columns = ["reader_code", "max_in_10min", "total_records"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    work = df.sort_values("issued_at").set_index("issued_at")
    rolled = work.groupby("reader_code")["id"].rolling(window).count()
    max_per_reader = rolled.groupby("reader_code").max().reset_index(name="max_in_10min")
    suspicious = max_per_reader[max_per_reader["max_in_10min"] >= threshold].copy()
    if suspicious.empty:
        return pd.DataFrame(columns=columns)
    totals = df.groupby("reader_code")["id"].size().to_dict()
    suspicious["total_records"] = suspicious["reader_code"].map(totals)
    suspicious["max_in_10min"] = suspicious["max_in_10min"].astype(int)
    return suspicious.sort_values("max_in_10min", ascending=False)[columns].reset_index(drop=True)

def to_table(df, headers=None):
    """DataFrame-ді HTML кестесіне айналдыру."""
    if headers:
        df = df[list(headers)].rename(columns=headers)
    return df.to_html(classes="table", index=False, border=0, na_rep="—")