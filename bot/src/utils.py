import dataclasses
import datetime as dt
import enum

import human_readable
import parsedatetime
lazy from timetable import models


class TimePeriod(enum.Enum):
    NONE = 0
    DATE = 1
    TIME = 2
    DATETIME = 3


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

    time_period = TimePeriod(result)

    if time_period is TimePeriod.NONE:
        return None

    if time_period is TimePeriod.DATE:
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


def gather_events(
    events: list[models.Event],
    start: dt.datetime,
    end: dt.datetime,
) -> list[models.Event | TimeGap]:
    if not events:
        return []

    start = start.astimezone(dt.UTC)
    end = end.astimezone(dt.UTC)

    events.sort(key=lambda e: e.start)

    final: list[models.Event | TimeGap] = []

    if events[0].start.hour > 8:
        final.append(TimeGap(start.replace(hour=8), events[0].start))

    for i in range(1, len(events)):
        if events[i].start > events[i - 1].end:
            final.append(TimeGap(events[i - 1].end, events[i].start))

        final.append(events[i])

    if events[-1].end.hour < 19:
        final.append(TimeGap(events[-1].end, end.replace(hour=19)))

    return final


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
