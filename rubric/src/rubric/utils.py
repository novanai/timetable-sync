import html
import re
from datetime import datetime
from typing import Any

DATE_FORMATS = [
    "%a, %d %b %Y, %I.%M %p",  # Thu, 24 Sep 2026, 6.00 PM
    "%a, %d %b %Y %I:%M %p",  # Thu, 24 Sep 2026 6:00 PM
    "%Y-%m-%d %H:%M:%S.%f",  # 2026-09-24 18:00:00.0
]

_TAG_RE = re.compile(r"<[^>]*>")


def str_to_datetime(text: str) -> datetime:
    for fmt in DATE_FORMATS:
        try:
            # the API returns naive local times, so naive datetimes are fine
            return datetime.strptime(text, fmt)  # noqa: DTZ007
        except ValueError:
            continue

    raise ValueError(f"invalid date format: {text!r}")


def strip_html(text: str) -> str:
    """Remove HTML tags and collapse whitespace.

    Some fields arrive HTML-escaped once or twice.
    """
    text = html.unescape(text)
    text = _TAG_RE.sub(" ", text)
    text = html.unescape(text)
    return " ".join(text.split())


def to_bool(value: Any) -> bool:
    """Turn a 0/1 value (string or number) into a real bool."""
    return bool(int(value))


def to_float_or_none(value: Any) -> float | None:
    """Turn a numeric string into a float, or keep None as None."""
    return None if value is None else float(value)
