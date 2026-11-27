"""Matplotlib графиктерін PNG файл ретінде сақтау (14-лаб + жеке тапсырмалар)."""
import threading
from datetime import timedelta
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from . import analytics

BAR_COLOR = "#2F5D8A"
STATUS_COLORS = {
    "ISSUED": "#2c7a3f",
    "OVERDUE": "#B3261E",
    "RETURNED": "#F2B134",
}
STATUS_NAMES = {
    "ISSUED": "Берілді",
    "OVERDUE": "Кешіктірілді",
    "RETURNED": "Қайтарылды",
}

_lock = threading.Lock()

def _finish(fig, out_dir, name):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out / name, dpi=110)
    plt.close(fig)
    return name

def _no_data(ax):
    ax.text(0.5, 0.5, "Деректер жоқ", ha="center", va="center",
            transform=ax.transAxes, fontsize=14, color="#666")
    ax.set_axis_off()

def loans_by_genre(df, out_dir):
    """14-лаб БАЗАЛЫҚ ДЕҢГЕЙ: Тор (grid) және орташа мән сызығы (axvline)."""
    data = analytics.by_genre(df).sort_values("count")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    if data["count"].sum() == 0:
        _no_data(ax)
    else:
        bars = ax.barh(data["label"], data["count"], color="#3B7A57")
        ax.bar_label(bars, padding=3)
        mean_val = data["count"].mean()
        ax.axvline(mean_val, color="#B3261E", linestyle="--", linewidth=1.5,
                   label=f"Орташа мән: {mean_val:.1f}")
        ax.grid(axis="x", linestyle=":", alpha=0.6)
        ax.legend()
        ax.set_xlabel("Берілім саны")
        ax.set_title("Жанр бойынша кітап берілімі (орташа мән сызығымен)")
        ax.spines[["top", "right"]].set_visible(False)
    return _finish(fig, out_dir, "loans_by_genre.png")

def status_share(df, out_dir):
    """Статус бойынша үлес (дөңгелек диаграмма)."""
    data = analytics.by_status(df)
    data = data[data["count"] > 0]
    fig, ax = plt.subplots(figsize=(5.6, 4.2))
    if data.empty:
        _no_data(ax)
    else:
        labels = [f"{label}\n{count} ({share:.0f}%)"
                  for label, count, share in zip(data["label"], data["count"], data["share"])]
        ax.pie(
            data["count"],
            labels=labels,
            colors=[STATUS_COLORS[s] for s in data["status"]],
            startangle=90,
            counterclock=False,
            wedgeprops={"edgecolor": "white", "linewidth": 1.5},
        )
        ax.set_title("Берілім статустарының үлесі")
    return _finish(fig, out_dir, "status_share.png")

def loans_per_day(df, out_dir, days=None):
    """14-лаб КҮРДЕЛІ ДЕҢГЕЙ: Соңғы N күн (7, 14, 30) бойынша график."""
    work_df = df.copy()
    if days is not None and not work_df.empty:
        max_date = work_df["issued_at"].max()
        cutoff = max_date - timedelta(days=days)
        work_df = work_df[work_df["issued_at"] >= cutoff]
        filename = f"loans_per_day_{days}.png"
        title = f"Күн сайынғы берілім (соңғы {days} күн)"
    else:
        filename = "loans_per_day.png"
        title = "Күн сайынғы берілім графигі"

    data = analytics.per_day(work_df)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    if data.empty:
        _no_data(ax)
    else:
        ax.plot(data["date"], data["count"], marker="o", color=BAR_COLOR)
        ax.set_title(title)
        ax.set_ylabel("Берілім саны")
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", alpha=0.3)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
        ax.spines[["top", "right"]].set_visible(False)
        fig.autofmt_xdate()
    return _finish(fig, out_dir, filename)

def top_readers_chart(df, out_dir, n=8):
    """Ең белсенді оқырмандар."""
    data = analytics.top_readers(df, n=n).sort_values("books")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    if data.empty:
        _no_data(ax)
    else:
        bars = ax.barh(data["reader_code"], data["books"], color="#7A5C99")
        ax.bar_label(bars, padding=3)
        ax.set_xlabel("Алған кітап саны")
        ax.set_title("Ең белсенді оқырмандар")
        ax.spines[["top", "right"]].set_visible(False)
    return _finish(fig, out_dir, "top_readers.png")

def stacked_status_by_day(df, out_dir):
    """14-лаб ОРТА ДЕҢГЕЙ: Күн мен статус бойынша жиынтық бағаналы график (stacked bar)."""
    fig, ax = plt.subplots(figsize=(8, 4.2))
    if df.empty:
        _no_data(ax)
    else:
        piv = df.pivot_table(
            index=df["issued_at"].dt.date,
            columns="status",
            values="id",
            aggfunc="count",
            fill_value=0,
        )
        dates = [d.strftime("%d.%m") for d in piv.index]
        bottom = pd.Series([0] * len(piv), index=piv.index)
        for st in ["ISSUED", "RETURNED", "OVERDUE"]:
            if st in piv.columns:
                vals = piv[st]
                ax.bar(dates, vals, bottom=bottom, label=STATUS_NAMES[st], color=STATUS_COLORS[st])
                bottom = bottom + vals
        ax.set_title("Күн және статус бойынша жиынтық график (Stacked Bar)")
        ax.set_ylabel("Берілім саны")
        ax.grid(axis="y", alpha=0.3)
        ax.legend()
        ax.spines[["top", "right"]].set_visible(False)
    return _finish(fig, out_dir, "stacked_status.png")

def build_all(df, out_dir, days=None):
    with _lock:
        return {
            "by_genre": loans_by_genre(df, out_dir),
            "by_status": status_share(df, out_dir),
            "per_day": loans_per_day(df, out_dir, days=days),
            "top_readers": top_readers_chart(df, out_dir),
            "stacked": stacked_status_by_day(df, out_dir),
        }