import datetime as dt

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
    if start:
        try:
            start_date = dt.datetime.fromisoformat(start)
        except ValueError:
            date = str_to_datetime(start)
            start_date = date[1] if date else None
    else:
        start_date = dt.datetime.now(dt.UTC).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

    if start_date is None:
        await ctx.respond("Invalid start time.", flags=hikari.MessageFlag.EPHEMERAL)
        return

    if range_ is None and end is None:
        async with db.acquire() as conn:
            range_row = await conn.fetchrow(
                "SELECT range_type FROM default_ranges WHERE user_id = $1", ctx.user.id
            )
        if range_row:
            range_ = range_row["range_type"]

    if range_ == "week":
        start_date = start_date - dt.timedelta(days=start_date.weekday())
        end_date = start_date + dt.timedelta(weeks=1)
    elif end:
        try:
            end_date = dt.datetime.fromisoformat(end)
        except ValueError:
            date = str_to_datetime(end, include_day=True)
            end_date = date[1] if date else None
    else:
        range_ = "day"
        end_date = start_date + dt.timedelta(days=1)

    if end_date is None:
        await ctx.respond("Invalid end time.", flags=hikari.MessageFlag.EPHEMERAL)
        return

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


@arc.loader
def loader(client: arc.GatewayClient) -> None:
    client.add_plugin(plugin)
