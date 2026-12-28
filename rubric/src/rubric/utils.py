import html
import re
from datetime import datetime
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs, urlparse

if TYPE_CHECKING:
    from collections.abc import Callable

DATE_FORMATS = [
    "%a, %d %b %Y, %I.%M %p",  # Thu, 24 Sep 2026, 6.00 PM
    "%a, %d %b %Y %I:%M %p",  # Thu, 24 Sep 2026 6:00 PM
    "%Y-%m-%d %H:%M:%S.%f",  # 2026-09-24 18:00:00.0
]

_TAG_RE = re.compile(r"<[^>]*>")


def str_to_datetime(text: str) -> datetime:
    """Parse one of the API's date strings.

    Parameters
    ----------
    text
        The date string to parse.

    Returns
    -------
    datetime
        The parsed naive datetime.

    Raises
    ------
    ValueError
        If no known format matches.
    """
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt)  # noqa: DTZ007
        except ValueError:
            continue

    raise ValueError(f"invalid date format: {text!r}")


def strip_html(text: str) -> str:
    """Remove HTML tags and collapse whitespace.

    Parameters
    ----------
    text
        The text to clean. Some fields arrive HTML-escaped once or twice.

    Returns
    -------
    str
        The text with all markup removed and whitespace collapsed to single
        spaces.
    """
    text = html.unescape(text)
    text = _TAG_RE.sub(" ", text)
    text = html.unescape(text)
    return " ".join(text.split())


def to_bool(value: Any) -> bool:
    """Turn an API boolean into a real ``bool``.

    Parameters
    ----------
    value
        A ``'0'``/``'1'`` string or number.

    Returns
    -------
    bool
        The value as a real boolean.
    """
    return bool(int(value))


def to_float(value: Any) -> float:
    """Turn an API numeric value into a ``float``.

    Parameters
    ----------
    value
        A numeric string or number.

    Returns
    -------
    float
        The value as a float.
    """
    return float(value)


def and_then[T, U](value: T | None, convert: Callable[[T], U]) -> U | None:
    """Apply a conversion only when a value is present.

    Parameters
    ----------
    value
        The value to check
    convert
        Turns the value into its proper type. Only called when the value
        is not ``None``.

    Returns
    -------
    U | None
        The converted value, or ``None`` if there was nothing to convert.
    """
    return convert(value) if value is not None else None


def url_query_param(url: str, key: str) -> str | None:
    """Pull a query-string value out of a URL.

    Parameters
    ----------
    url
        The URL to inspect. Search results hide
        the event id in the 'destination' field this way.
    key
        The query-string key to look for.

    Returns
    -------
    str | None
        The first value for ``key``, or ``None`` if it is absent.
    """
    return parse_qs(urlparse(url).query).get(key, [None])[0]
