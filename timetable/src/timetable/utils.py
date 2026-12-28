from __future__ import annotations

import collections
import datetime as dt
import functools
import logging
import re
import typing
from uuid import UUID

from timetable import __version__, models
lazy from timetable import api as api_

logger = logging.getLogger(__name__)


def is_str_list(val: list[typing.Any]) -> typing.TypeGuard[list[str]]:
    """Determines whether all objects in the list are strings."""
    return all(isinstance(x, str) for x in val)


@functools.lru_cache(maxsize=4096)
def parse_weeks(weeks: str) -> tuple[int, ...]:
    """Parse a weeks string into a tuple of week numbers."""
    final: list[int] = []

    for group in weeks.split(","):
        parts = group.strip().split("-")

        if len(parts) == 1:
            final.append(int(parts[0]))
        elif len(parts) == 2:
            final.extend(range(int(parts[0]), int(parts[1]) + 1))

    # tuple so cached callers can't mutate the shared object
    return tuple(final)


# TODO: this might need to include summer dates for those modules?
def default_year_start_end_dates() -> tuple[dt.datetime, dt.datetime]:
    """Get default start and end dates for the academic year.

    * Default start date: Sept 1
    * Default end date: Aug 31

    Returns
    -------
    tuple[datetime.datetime, datetime.datetime]
        The start and end dates.
    """
    now = dt.datetime.now(dt.timezone.utc)
    start_year = now.year if now.month >= 9 else now.year - 1
    start = dt.datetime(start_year, 9, 1, tzinfo=dt.timezone.utc)
    end = dt.datetime(start_year + 1, 8, 31, tzinfo=dt.timezone.utc)
    return (start, end)


def resolve_date_range(
    start: dt.datetime | None = None, end: dt.datetime | None = None
) -> tuple[dt.datetime, dt.datetime]:
    """Resolve start/end datetimes for a query, defaulting to the academic year."""
    start_default, end_default = default_year_start_end_dates()
    start = (start or start_default).astimezone(dt.UTC)
    end = (end or end_default).astimezone(dt.UTC)

    if not (start_default <= start <= end_default) or not (
        start_default <= end <= end_default
    ):
        logger.warning(
            f"{start} and {end} datetimes not within the current academic year range"
        )

    if start > end:
        raise ValueError("Start datetime cannot be later than end datetime")

    return start, end


async def resolve_to_category_items(
    original_codes: dict[models.CategoryType, list[str]],
    api: api_.API,
) -> dict[models.CategoryType, list[models.BasicCategoryItem]]:
    """Resolve codes to category items, grouped by category type."""

    async def resolve_from_uuid(
        category_type: models.CategoryType, item_id: UUID
    ) -> models.BasicCategoryItem:
        return await api.get_category_item(item_id) or await api.fetch_category_item(
            category_type, item_id
        )

    async def resolve_from_code(
        category_type: models.CategoryType, code: str
    ) -> models.BasicCategoryItem | None:
        # try from cache
        category = await api.get_category(
            category_type, query=code, limit=1, items_type=models.BasicCategoryItem
        )
        if category and category.items:
            return category.items[0]

        # fallback to fetch
        category = await api.fetch_category(
            category_type, query=code, items_type=models.BasicCategoryItem
        )
        if category.items:
            return category.items[0]

        return None

    codes: dict[models.CategoryType, list[models.BasicCategoryItem]] = (
        collections.defaultdict(list)
    )

    for group, cat_codes in original_codes.items():
        for code in cat_codes:
            try:
                item_id = UUID(code)
                item = await resolve_from_uuid(group, item_id)
            except ValueError:
                item = await resolve_from_code(group, code)
                if not item:
                    raise models.InvalidCodeError(code)

            codes[group].append(item)

    return codes


async def gather_events(
    group_identities: dict[models.CategoryType, list[UUID]],
    start_date: dt.datetime | None,
    end_date: dt.datetime | None,
    api: api_.API,
) -> list[models.Event]:
    """Gather timetable events for the given category item identities."""
    timetables_to_fetch: dict[models.CategoryType, list[UUID]] = (
        collections.defaultdict(list)
    )
    events: list[models.Event] = []

    start: dt.datetime | None = None
    end: dt.datetime | None = None
    if start_date is not None or end_date is not None:
        start, end = resolve_date_range(start_date, end_date)

    for group, identities in group_identities.items():
        timetables = await api.get_category_item_timetables(identities)
        for identity, timetable in zip(identities, timetables, strict=True):
            if timetable is None:
                timetables_to_fetch[group].append(identity)
                continue

            if start is not None and end is not None:
                timetable.events = [
                    event for event in timetable.events if start <= event.start <= end
                ]
            events.extend(timetable.events)

    for group, identities in timetables_to_fetch.items():
        timetables = await api.fetch_category_items_timetables(
            group,
            identities,
            start=start_date,
            end=end_date,
        )
        for timetable in timetables:
            events.extend(timetable.events)

    return events


# Converted to python and modified from
# https://github.com/HubSpot/humanize/blob/master/src/humanize.js#L439-L475
SMALL_WORDS = re.compile(
    r"\b(a|an|and|at|but|by|de|en|for|if|in|of|on|or|the|to|via|vs?\.?)\b",
    re.IGNORECASE,
)
INTERNAL_CAPS = re.compile(r"\S+[A-Z]+\S*")
SPLIT_ON_WHITESPACE = re.compile(r"\s+")
SPLIT_ON_HYPHENS = re.compile(r"-")


@functools.lru_cache(maxsize=4096)
def title_case(text: str) -> str:
    """Convert a string to title case."""

    def do_title_case(
        _text: str, hyphenated: bool = False, first_or_last: bool = True
    ) -> str:
        title_cased_array: list[str] = []
        string_array = re.split(
            SPLIT_ON_HYPHENS if hyphenated else SPLIT_ON_WHITESPACE, _text
        )

        for index, word in enumerate(string_array):
            if "-" in word:
                title_cased_array.append(
                    do_title_case(
                        word, True, index == 0 or index == len(string_array) - 1
                    )
                )
                continue

            if first_or_last and (index == 0 or index == len(string_array) - 1):
                title_cased_array.append(
                    word.capitalize() if not INTERNAL_CAPS.search(word) else word
                )
                continue

            if INTERNAL_CAPS.search(word):
                title_cased_array.append(word)
            elif SMALL_WORDS.search(word):
                title_cased_array.append(word.lower())
            else:
                title_cased_array.append(word.capitalize())

        return (
            "-".join(title_cased_array) if hyphenated else " ".join(title_cased_array)
        )

    return do_title_case(text)


ICS_TEXT_CACHE_SIZE = 16384
"""Maximum number of distinct ics content values memoised by ``_format_ics_text``."""


@functools.lru_cache(maxsize=ICS_TEXT_CACHE_SIZE)
def _format_ics_text(text: str) -> str:
    """Format text for ics format."""
    return (
        text.replace(r"\N", "\n")
        .replace("\\", "\\\\")
        .replace(";", r"\;")
        .replace(",", r"\,")
        .replace("\r\n", r"\n")
        .replace("\n", r"\n")
    )


def _format_ics_datetime(value: dt.datetime) -> str:
    """Format a datetime for ics format. This assumes the datetime is in UTC."""
    return (
        f"{value.year:04d}{value.month:02d}{value.day:02d}"
        f"T{value.hour:02d}{value.minute:02d}{value.second:02d}Z"
    )


def _fold_ics_line(line: str) -> str:
    """Fold a content line to RFC 5545 section 3.1 (75 octets, CRLF + space)."""
    if len(line) <= 75 and line.isascii():
        return line
    encoded = line.encode("utf-8")
    if len(encoded) <= 75:
        return line
    pieces: list[str] = []
    start = 0
    while start < len(encoded):
        end = min(start + (75 if not pieces else 74), len(encoded))
        while end < len(encoded) and (encoded[end] & 0xC0) == 0x80:
            end -= 1
        pieces.append(encoded[start:end].decode("utf-8"))
        start = end
    return "\r\n ".join(pieces)


def to_ics_file(events: list[models.Event]) -> bytes:
    """Generate an RFC 5545 ICS file from the given events."""
    parts: list[str] = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "METHOD:PUBLISH",
        f"PRODID:-//timetable.redbrick.dcu.ie//TimetableSync {__version__}//EN",
        f"DTSTAMP:{_format_ics_datetime(dt.datetime.now(dt.timezone.utc))}",
    ]

    append = parts.append
    for item in events:
        last_modified = _format_ics_datetime(item.last_modified)
        append("BEGIN:VEVENT")
        append(f"UID:{item.identity}")
        append(f"DTSTAMP:{last_modified}")
        append(f"LAST-MODIFIED:{last_modified}")
        append(f"DTSTART:{_format_ics_datetime(item.start)}")
        append(f"DTEND:{_format_ics_datetime(item.end)}")
        append(_fold_ics_line(f"SUMMARY:{_format_ics_text(item.extras.summary_long)}"))
        append(
            _fold_ics_line(
                f"DESCRIPTION:{_format_ics_text(f'Details: {item.description or "[unknown]"}\nStaff: {item.staff_member or "[unknown]"}')}"
            )
        )
        append(
            _fold_ics_line(f"LOCATION:{_format_ics_text(item.extras.location_long)}")
        )
        append("CLASS:PUBLIC")
        append("END:VEVENT")

    append("END:VCALENDAR")

    return ("\r\n".join(parts) + "\r\n").encode("utf-8")
