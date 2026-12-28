import dataclasses
import datetime as dt

import human_readable
import parsedatetime
lazy from timetable import models


def str_to_datetime(
    parser: parsedatetime.Calendar,
    text: str,
    include_day: bool = False,
) -> tuple[str, dt.datetime] | None:
    """Parse an isoformatted datetime or human readable timestring into a properly formatting string and datetime."""
    try:
        time = dt.datetime.fromisoformat(text)
        return time.strftime("%H:%M %A %d %b %Y"), time
    except ValueError:
        pass

    time, result = parser.parseDT(text)
    assert isinstance(time, dt.datetime)

    if isinstance(result, parsedatetime.pdtContext):
        result = result.dateTimeFlag

    # parsedatetime's dateTimeFlag: 0 = nothing parsed, 1 = date only.
    if result == 0:
        return None

    if result == 1:
        name = time.strftime("%A %d %b %Y")
        time = time.replace(hour=0, minute=0, second=0, microsecond=0)
        if include_day:
            time += dt.timedelta(days=1)
    else:
        name = time.strftime("%H:%M %A %d %b %Y")

    relative = human_readable.day(time.date(), formatting="")
    if relative:
        name += f" ({relative})"

    return name, time


@dataclasses.dataclass
class TimeGap:
    start: dt.datetime
    end: dt.datetime


def free_periods(
    events: list[models.Event],
    window_start: dt.datetime,
    window_end: dt.datetime,
) -> list[TimeGap]:
    """Compute the free periods within [window_start, window_end) for a room."""
    intervals = sorted(
        clipped
        for clipped in (
            (max(e.start, window_start), min(e.end, window_end)) for e in events
        )
        if clipped[0] < clipped[1]
    )

    gaps: list[TimeGap] = []
    cursor = window_start
    for start, end in intervals:
        if start > cursor:
            gaps.append(TimeGap(cursor, start))
        cursor = max(cursor, end)

    if cursor < window_end:
        gaps.append(TimeGap(cursor, window_end))

    return gaps
