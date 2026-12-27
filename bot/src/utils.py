import human_readable
import parsedatetime
import enum
import datetime
from timetable import models, utils
import dataclasses


class TimePeriod(enum.Enum):
    NONE = 0
    DATE = 1
    TIME = 2
    DATETIME = 3


def str_to_datetime(
    parser: parsedatetime.Calendar,
    text: str,
    include_day: bool = False,
) -> tuple[str, datetime.datetime] | None:
    """Parse an isoformatted datetime or human readable timestring into a properly formatting string and datetime."""
    try:
        time = datetime.datetime.fromisoformat(text)
        return time.strftime("%H:%M %A %d %b"), time
    except ValueError:
        pass

    time, result = parser.parseDT(text)
    assert isinstance(time, datetime.datetime)

    if isinstance(result, parsedatetime.pdtContext):
        result = result.dateTimeFlag

    time_period = TimePeriod(result)

    if time_period is TimePeriod.NONE:
        return None

    if time_period is TimePeriod.DATE:
        name = time.strftime("%A %d %b")
        time = time.replace(hour=0, minute=0, second=0, microsecond=0)
        if include_day:
            time += datetime.timedelta(days=1)
    else:
        name = time.strftime("%H:%M %A %d %b")

    relative = human_readable.day(time.date(), formatting="")
    if relative:
        name += f" ({relative})"

    return name, time


@dataclasses.dataclass
class TimeGap:
    start: datetime.datetime
    end: datetime.datetime


def gather_events(
    events: list[models.utils.EventDisplayData],
    start: datetime.datetime,
    end: datetime.datetime,
) -> list[utils.EventDisplayData | TimeGap]:
    events.sort(key=lambda e: e.original_event.start)

    final: list[utils.EventDisplayData | TimeGap] = []

    event = events[0]
    if event.original_event.start.hour > 8:
        final.append(TimeGap(start.replace(hour=8), event.original_event.start))
        final.append(event)

    for i in range(1, len(events)):
        if events[i].original_event.start > events[i - 1].original_event.end:
            final.append(
                TimeGap(
                    events[i - 1].original_event.end,
                    events[i].original_event.start,
                )
            )

        final.append(event)

    if events[-1].original_event.end.hour < 19:
        final.append(TimeGap(events[-1].original_event.end, end.replace(hour=19)))

    return final
