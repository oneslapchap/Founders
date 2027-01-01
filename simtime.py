"""One-based simulation ticks. Legacy recordings use one tick per year or day."""
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def period(w):
    return 12 if w.get("calendar") == "month" else 1


def year(w, tick=None):
    return ((w["day"] if tick is None else tick) - 1) // period(w) + 1


def season(tick):
    # Forecast order is spring, summer, autumn, winter.
    return ((tick - 3) % 12) // 3


def date(w, tick):
    if period(w) == 12:
        return f"Year {year(w,tick)} · {MONTHS[(tick-1)%12]}"
    return f"{w.get('calendar','day').capitalize()} {tick}"
