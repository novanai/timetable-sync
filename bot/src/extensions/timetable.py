import datetime as dt
import zoneinfo

import arc
import hikari
import human_readable
from timetable import api as api_
from timetable import models
from timetable import utils as timetable_utils
lazy import parsedatetime

from src import autocomplete
from src import utils as utils_
lazy from src.database import Database

plugin = arc.GatewayPlugin("timetable")


@plugin.inject_dependencies
def str_to_datetime(
    text: str, include_day: bool = False, parser: parsedatetime.Calendar = arc.inject()
) -> tuple[str, dt.datetime] | None:
    return utils_.str_to_datetime(parser, text, include_day)


def parse_when(text: str | None, include_day: bool = False) -> dt.datetime | None:
    """Parse an isoformatted or human-readable datetime; None if invalid."""
    if text is None:
        return None

    try:
        return dt.datetime.fromisoformat(text)
    except ValueError:
        pass

    parsed = str_to_datetime(text, include_day=include_day)
    return parsed[1] if parsed else None


async def datetime_autocomplete(
    data: arc.AutocompleteData[arc.GatewayClient, str],
) -> dict[str, str]:
    if not (data.focused_option and data.focused_value):
        return {}

    values = str_to_datetime(data.focused_value)
    if not values:
        return {}

    name, time = values

    return {name: time.isoformat()}


async def resolve_range(
    start_date: dt.datetime,
    end: str | None,
    range_: str | None,
    user_id: int,
    db: Database,
) -> tuple[dt.datetime, dt.datetime] | None:
    """Resolve the query window; None when `end` is invalid."""
    if range_ is None and end is None:
        async with db.acquire() as conn:
            range_row = await conn.fetchrow(
                "SELECT range_type FROM default_ranges WHERE user_id = $1", user_id
            )
        if range_row:
            range_ = range_row["range_type"]

    if range_ == "week":
        start_date = start_date - dt.timedelta(days=start_date.weekday())
        return start_date, start_date + dt.timedelta(weeks=1)

    if end:
        end_date = parse_when(end, include_day=True)
        if end_date is None:
            return None
    else:
        end_date = start_date + dt.timedelta(days=1)

    return start_date, end_date


@plugin.include
@arc.slash_command("timetable", "Fetch a timetable.")
async def timetable_cmd(
    ctx: arc.GatewayContext,
    course: arc.Option[
        str | None,
        arc.StrParams(
            "The course to fetch a timetable for.",
            autocomplete_with=autocomplete.search_categories,
        ),
    ] = None,
    module: arc.Option[
        str | None,
        arc.StrParams(
            "The module to fetch a timetable for.",
            autocomplete_with=autocomplete.search_categories,
        ),
    ] = None,
    location: arc.Option[
        str | None,
        arc.StrParams(
            "The location to fetch a timetable for.",
            autocomplete_with=autocomplete.search_categories,
        ),
    ] = None,
    start: arc.Option[
        str | None,
        arc.StrParams(
            "The start time of events to fetch.",
            autocomplete_with=datetime_autocomplete,
        ),
    ] = None,
    end: arc.Option[
        str | None,
        arc.StrParams(
            "The end time of events to fetch.", autocomplete_with=datetime_autocomplete
        ),
    ] = None,
    range_: arc.Option[
        str | None,
        arc.StrParams(
            "The time range of events to fetch (defaults to your preference).",
            name="range",
            choices=["day", "week"],
        ),
    ] = None,
    api: api_.API = arc.inject(),
    db: Database = arc.inject(),
) -> None:
    if start is not None:
        start_date = parse_when(start)
        if start_date is None:
            await ctx.respond("Invalid start time.", flags=hikari.MessageFlag.EPHEMERAL)
            return
    else:
        start_date = dt.datetime.now(dt.UTC).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

    range_result = await resolve_range(start_date, end, range_, ctx.user.id, db)
    if range_result is None:
        await ctx.respond("Invalid end time.", flags=hikari.MessageFlag.EPHEMERAL)
        return

    start_date, end_date = range_result

    if end_date < start_date:
        await ctx.respond(
            "End time cannot be earlier than start time.",
            flags=hikari.MessageFlag.EPHEMERAL,
        )
        return

    if not (course or module or location):
        async with db.acquire() as conn:
            course_record = await conn.fetchrow(
                "SELECT course_id FROM default_courses WHERE user_id = $1", ctx.user.id
            )
            modules_record = await conn.fetch(
                "SELECT module_id FROM default_modules WHERE user_id = $1", ctx.user.id
            )

        items = await timetable_utils.resolve_to_category_items(
            {
                models.CategoryType.PROGRAMMES_OF_STUDY: [course_record["course_id"]]
                if course_record
                else [],
                models.CategoryType.MODULES: [m["module_id"] for m in modules_record],
            },
            api,
        )
    else:
        items = await timetable_utils.resolve_to_category_items(
            {
                models.CategoryType.PROGRAMMES_OF_STUDY: [course] if course else [],
                models.CategoryType.MODULES: [module] if module else [],
                models.CategoryType.LOCATIONS: [location] if location else [],
            },
            api,
        )

    identities = {
        group: [item.identity for item in group_items]
        for group, group_items in items.items()
    }

    events = await timetable_utils.gather_events(identities, start_date, end_date, api)

    await ctx.respond(embed=format_events(items, events, start_date, end_date))


def format_events(
    items: dict[models.CategoryType, list[models.BasicCategoryItem]],
    events: list[models.Event],
    start_date: dt.datetime,
    end_date: dt.datetime,
) -> hikari.Embed:
    descriptions = {
        group: [item.name for item in group_items]
        for group, group_items in items.items()
    }
    descriptions_list: list[str] = []
    # TODO: add display property for CategoryType and __iter__ method
    for group, title in (
        (models.CategoryType.PROGRAMMES_OF_STUDY, "Courses"),
        (models.CategoryType.MODULES, "Modules"),
        (models.CategoryType.LOCATIONS, "Locations"),
    ):
        if descriptions.get(group):
            descriptions_list.append(
                f"**{title}:** {', '.join(descriptions[group])}",
            )

    events_by_date: dict[dt.date, list[models.Event]] = {}
    for event in events:
        events_by_date.setdefault(event.start.date(), []).append(event)

    dates: set[dt.date] = set(events_by_date)
    date = start_date.date()
    while date < end_date.date():
        dates.add(date)
        date += dt.timedelta(days=1)

    sorted_dates = sorted(dates)
    now = dt.datetime.now(dt.UTC)

    embed = hikari.Embed(description="\n\n".join(descriptions_list))
    for date in sorted_dates:
        header = date.strftime("%A %d %b")
        tag = human_readable.day(date, formatting="")
        if tag:
            header += f" ({tag})"

        day_events = sorted(events_by_date.get(date, []), key=lambda e: e.start)
        if not day_events:
            embed.add_field(header, "*No events*")
            continue

        entry_lines: list[str] = []
        for e in day_events:
            name = e.extras.summary_long
            time_line = (
                f"🕒 <t:{int(e.start.timestamp())}:t>-<t:{int(e.end.timestamp())}:t> "
                f"📍 {e.extras.location}"
            )
            if e.end <= now:
                entry_lines.append(f"~~{name}~~\n~~{time_line}~~")
            else:
                if e.start <= now:
                    name = f"▶️ {name}"
                entry_lines.append(f"{name}\n{time_line}")

        if date == now.date():
            past_count = sum(1 for e in day_events if e.end <= now)
            entry_lines.insert(past_count, f"⬇ <t:{int(now.timestamp())}:t>")

        # Discord fields max out at 1024 characters; split heavy days across
        # continuation fields rather than truncating events away.
        field = ""
        index = 0
        for entry in entry_lines:
            chunk = f"{field}\n\n{entry}" if field else entry
            if len(chunk) > 1024 and field:
                embed.add_field(
                    header if index == 0 else f"{header} (cont. {index})", field
                )
                index += 1
                field = entry
            else:
                field = chunk
        if field:
            embed.add_field(
                header if index == 0 else f"{header} (cont. {index})", field
            )

    embed.set_footer(f"{len(events)} event{'' if len(events) == 1 else 's'}")

    return embed


def resolve_building(query: str) -> list[tuple[str, str]]:
    """Resolve a user-supplied building query into (campus, building code) pairs."""
    query = query.strip().upper()
    if "." in query:
        campus_query, _, building_query = query.partition(".")
        campuses = (
            [campus_query]
            if campus_query in models.BUILDINGS
            else list(models.BUILDINGS)
        )
    else:
        building_query = query
        campuses = list(models.BUILDINGS)

    return [
        (campus, code)
        for campus in campuses
        for code, name in models.BUILDINGS[campus].items()
        if code == building_query
        or name.upper() == query
        or (len(query) > 1 and name.upper().startswith(query))
    ]


def resolve_day(date: str | None) -> dt.date | None:
    """Resolve a user-supplied date query into a date; None if invalid."""
    if date is None:
        return dt.datetime.now(dt.UTC).date()

    parsed = parse_when(date)
    return parsed.date() if parsed else None


def room_status(
    gaps: list[utils_.TimeGap], window_start: dt.datetime, window_end: dt.datetime
) -> str:
    if not gaps:
        return "Busy all day"
    if len(gaps) == 1 and gaps[0].start == window_start and gaps[0].end == window_end:
        return "Free all day"
    return "Free " + ", ".join(
        f"<t:{int(gap.start.timestamp())}:t>-<t:{int(gap.end.timestamp())}:t>"
        for gap in gaps
    )


@plugin.include
@arc.slash_command("freerooms", "Find which rooms in a building are free.")
async def freerooms_cmd(
    ctx: arc.GatewayContext,
    building: arc.Option[
        str,
        arc.StrParams("The building to search, e.g. C or GLA.C."),
    ],
    date: arc.Option[
        str | None,
        arc.StrParams("The date to search.", autocomplete_with=datetime_autocomplete),
    ] = None,
    api: api_.API = arc.inject(),
) -> None:
    matches = resolve_building(building)
    if not matches:
        await ctx.respond(
            "Unknown building. Try a code like `C` or `GLA.C`, or a name like `Henry Grattan`.",
            flags=hikari.MessageFlag.EPHEMERAL,
        )
        return

    day = resolve_day(date)
    if day is None:
        await ctx.respond("Invalid date.", flags=hikari.MessageFlag.EPHEMERAL)
        return

    dublin = zoneinfo.ZoneInfo("Europe/Dublin")
    window_start = dt.datetime(day.year, day.month, day.day, 8, tzinfo=dublin)
    window_end = dt.datetime(day.year, day.month, day.day, 18, tzinfo=dublin)

    category = await api.get_category(
        models.CategoryType.LOCATIONS, items_type=models.BasicCategoryItem
    )
    if category is None:
        await ctx.respond(
            "Locations are still warming; try again shortly.",
            flags=hikari.MessageFlag.EPHEMERAL,
        )
        return

    wanted = set(matches)
    items = [
        item
        for item in category.items
        if any(
            (loc.campus, loc.building) in wanted
            for loc in models.Location.from_str(item.name)
        )
    ]
    if not items:
        await ctx.respond(
            "No rooms found for that building.", flags=hikari.MessageFlag.EPHEMERAL
        )
        return

    day_start = dt.datetime(day.year, day.month, day.day, tzinfo=dt.UTC)
    timetables = await api.fetch_category_items_timetables(
        models.CategoryType.LOCATIONS,
        [item.identity for item in items],
        start=day_start,
        end=day_start + dt.timedelta(days=1),
    )
    # The API omits entries for rooms with no events, so map by identity.
    timetables_by_identity = {timetable.identity: timetable for timetable in timetables}

    def floor_rank(campus_floor: tuple[str, str]) -> tuple[int, str]:
        floor = campus_floor[1]
        if floor == "B":
            return (0, floor)
        if floor == "G":
            return (1, floor)
        if floor.isdigit():
            return (2, floor.zfill(4))
        return (3, floor)

    lines_by_floor: dict[tuple[str, str], list[str]] = {}
    for item in items:
        timetable = timetables_by_identity.get(item.identity)
        locations = models.Location.from_str(item.name)
        floor = locations[0].floor if locations else "?"
        campus = locations[0].campus if locations else ""

        gaps = utils_.free_periods(
            timetable.events if timetable else [], window_start, window_end
        )

        room = item.name.split(".", 1)[-1]
        lines_by_floor.setdefault((campus, floor), []).append(
            f"**{room}** {room_status(gaps, window_start, window_end)}"
        )

    labels = ", ".join(
        f"{models.BUILDINGS[campus][code]} ({campus}.{code})"
        for campus, code in matches
    )
    embed = hikari.Embed(description=f"**{labels}** — {day.strftime('%A %d %b')}")

    for campus_floor in sorted(lines_by_floor, key=floor_rank):
        campus, floor = campus_floor
        title = (
            f"Floor {floor}"
            if len({c for c, _ in lines_by_floor}) == 1
            else f"{campus} Floor {floor}"
        )
        embed.add_field(title, "\n".join(lines_by_floor[campus_floor]))

    await ctx.respond(embed=embed)


@arc.loader
def loader(client: arc.GatewayClient) -> None:
    client.add_plugin(plugin)
