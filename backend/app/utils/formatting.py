from datetime import datetime, timezone
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def format_ist(iso_or_dt) -> str:
    if iso_or_dt is None:
        return ""
    if isinstance(iso_or_dt, str):
        dt = datetime.fromisoformat(iso_or_dt.replace("Z", "+00:00"))
    else:
        dt = iso_or_dt
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST")


def format_inr(amount) -> str:
    """Format a number using Indian digit grouping (e.g., ₹1,25,085.00)."""
    if amount is None:
        return "—"
    try:
        val = float(amount)
    except (TypeError, ValueError):
        return str(amount)
    negative = val < 0
    val = abs(val)
    rounded = f"{val:.2f}"
    integer_part, decimal_part = rounded.split(".")
    if len(integer_part) > 3:
        last3 = integer_part[-3:]
        rest = integer_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ",".join(groups) + "," + last3
    else:
        formatted = integer_part
    suffix = f".{decimal_part}" if decimal_part != "00" else ""
    prefix = "-₹" if negative else "₹"
    return f"{prefix}{formatted}{suffix}"
