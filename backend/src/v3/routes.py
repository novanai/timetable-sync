import asyncio
import collections
import datetime as dt
import enum
import logging
import time
import uuid
from typing import Annotated
from uuid import UUID

import icalendar
import msgspec
from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query, Response
from rubric import BasicEvent, RubricAPI
from rubric import __version__ as rubric_version
from timetable import models, utils
from timetable.api import API as TimetableAPI  # noqa: N811,TC002

from src import metrics
from src.dependencies import (
    RUBRIC_UNIVERSITY_ID,
    get_rubric_api,
    get_timetable_api,
)

logger = logging.getLogger(__name__)


class ExtraDetails(enum.Enum):
    NONE = "none"
    ALL = "all"
    ONLY = "only"


class CategoryType(enum.Enum):
    COURSE = "course"
    MODULE = "module"
    LOCATION = "location"

    def to_model(self) -> models.CategoryType:
        match self:
            case CategoryType.COURSE:
                return models.CategoryType.PROGRAMMES_OF_STUDY
            case CategoryType.MODULE:
                return models.CategoryType.MODULES
            case CategoryType.LOCATION:
                return models.CategoryType.LOCATIONS


timetable_router = APIRouter(prefix="/timetable")

_identity_names: dict[uuid.UUID, str] = {}


async def _identity_name(
    timetable_api: TimetableAPI, category_type: models.CategoryType, item_id: uuid.UUID
) -> str:
    name = _identity_names.get(item_id)
    if name is None:
        item = await timetable_api.get_category_item(
            item_id
        ) or await timetable_api.fetch_category_item(category_type, item_id)
        name = item.name
        if len(_identity_names) >= 4096:
            _identity_names.clear()
        _identity_names[item_id] = name
    return name


@timetable_router.get("/category/{category_type}/items")
async def get_timetable_category_items(
    timetable_api: Annotated[TimetableAPI, Depends(get_timetable_api)],
    category_type: Annotated[CategoryType, Path()],
    query: Annotated[str | None, Query()] = None,
) -> Response:
    start = time.perf_counter()
    used_cache: bool = True

    category = await timetable_api.get_category(
        category_type.to_model(), query=query, items_type=models.BasicCategoryItem
    )
    if not category:
        used_cache = False
        category = await timetable_api.fetch_category(
            category_type.to_model(), query=query, items_type=models.BasicCategoryItem
        )

    data = msgspec.json.encode(category.items)

    duration = time.perf_counter() - start
    metrics.REQUEST_LATENCY.labels(
        endpoint="/v3/timetable/category/:category_type/items", used_cache=used_cache
    ).observe(duration)

    return Response(
        content=data,
        media_type="application/json",
    )


@timetable_router.get("/category/{category_type}/items/{item_id}")
async def get_timetable_category_item(
    timetable_api: Annotated[TimetableAPI, Depends(get_timetable_api)],
    category_type: Annotated[CategoryType, Path()],
    item_id: Annotated[UUID, Path()],
) -> Response:
    start = time.perf_counter()
    used_cache: bool = True

    item = await timetable_api.get_category_item(item_id)
    if not item:
        used_cache = False
        await timetable_api.fetch_category_item(category_type.to_model(), item_id)

    data = msgspec.json.encode(item)

    duration = time.perf_counter() - start
    metrics.REQUEST_LATENCY.labels(
        endpoint="/v3/timetable/category/:category_type/items/:item_id",
        used_cache=used_cache,
    ).observe(duration)

    return Response(
        content=data,
        media_type="application/json",
    )


@timetable_router.get("/category/{category_type}/items/{item_id}/events")
async def get_timetable_category_item_events(
    *,
    timetable_api: Annotated[TimetableAPI, Depends(get_timetable_api)],
    category_type: Annotated[CategoryType, Path()],
    item_id: Annotated[UUID, Path()],
    start: Annotated[dt.datetime | None, Query()] = None,
    end: Annotated[dt.datetime | None, Query()] = None,
    extra_details: Annotated[ExtraDetails, Query()] = ExtraDetails.NONE,  # noqa: ARG001
    media_type: Annotated[str, Header()] = "text/calendar",
) -> Response:
    start_ = time.perf_counter()

    if media_type not in {"text/calendar", "application/json"}:
        raise HTTPException(400, "Invalid media type provided.")

    identities = {category_type.to_model(): [item_id]}
    events = await utils.gather_events(identities, start, end, timetable_api)

    if media_type == "text/calendar":
        timetable = utils.to_ics_file(events)
    else:
        assert media_type == "application/json"
        # TODO: handle extra_details (filtering is not implemented yet)
        timetable = msgspec.json.encode(events)

    duration = time.perf_counter() - start_
    metrics.REQUEST_LATENCY.labels(
        endpoint="/v3/timetable/category/:category_type/items/:item_id/events",
        used_cache=None,
    ).observe(duration)
    metrics.EVENTS_CATEGORY_IDENTITY_COUNT.labels(
        name=await _identity_name(timetable_api, category_type.to_model(), item_id),
        identity=item_id,
    ).inc()
    metrics.EVENTS_COUNT.labels(category_type=category_type.to_model().name).observe(
        len(events)
    )

    return Response(
        content=timetable,
        media_type=media_type,
    )


@timetable_router.get(
    "/events",
)
async def get_timetable_calendar_events(
    *,
    timetable_api: Annotated[TimetableAPI, Depends(get_timetable_api)],
    course: Annotated[
        list[UUID],
        Query(),
    ] = [],
    module: Annotated[
        list[UUID],
        Query(),
    ] = [],
    location: Annotated[
        list[UUID],
        Query(),
    ] = [],
    start: Annotated[dt.datetime | None, Query()] = None,
    end: Annotated[dt.datetime | None, Query()] = None,
    extra_details: Annotated[ExtraDetails, Query()] = ExtraDetails.NONE,  # noqa: ARG001
    media_type: Annotated[str, Header()] = "text/calendar",
) -> Response:
    start_ = time.perf_counter()
    if not course and not module and not location:
        raise HTTPException(
            status_code=400, detail="No course(s), module(s) or location(s) provided."
        )

    if media_type not in {"text/calendar", "application/json"}:
        raise HTTPException(400, "Invalid media type provided.")

    identities = {
        models.CategoryType.PROGRAMMES_OF_STUDY: course,
        models.CategoryType.MODULES: module,
        models.CategoryType.LOCATIONS: location,
    }

    events = await utils.gather_events(identities, start, end, timetable_api)

    if media_type == "text/calendar":
        timetable = utils.to_ics_file(events)
    else:
        assert media_type == "application/json"
        # TODO: handle extra_details (filtering is not implemented yet)
        timetable = msgspec.json.encode(events)

    duration = time.perf_counter() - start_
    metrics.REQUEST_LATENCY.labels(
        endpoint="/v3/timetable/events", used_cache=None
    ).observe(duration)
    for category_type, ids in identities.items():
        for item_id in ids:
            metrics.EVENTS_CATEGORY_IDENTITY_COUNT.labels(
                name=await _identity_name(timetable_api, category_type, item_id),
                identity=item_id,
            ).inc()
    metrics.EVENTS_COUNT.labels(
        category_type=",".join(
            sorted(
                [category_type.name for category_type, ids in identities.items() if ids]
            )
        )
    ).observe(len(events))

    return Response(
        content=timetable,
        media_type=media_type,
    )


rubric_router = APIRouter(prefix="/rubric")


def generate_rubric_ical_file(
    societies: dict[str, list[BasicEvent]],
) -> bytes:
    """Generate an ical file from rubric society events.

    Rubric events only provide a start time, so events default to a 1 hour duration.
    """
    calendar = icalendar.Calendar()
    calendar.add("METHOD", "PUBLISH")
    calendar.add(
        "PRODID", f"-//timetable.redbrick.dcu.ie//TimetableSync {rubric_version}//EN"
    )
    calendar.add("VERSION", "2.0")
    calendar.add("DTSTAMP", dt.datetime.now(dt.timezone.utc))

    for society_name, events in societies.items():
        for event in events:
            ical_event = icalendar.Event()
            ical_event.add("UID", uuid.uuid4())
            ical_event.add("LAST-MODIFIED", event.date)
            ical_event.add("DTSTART", event.date)
            ical_event.add("DTEND", event.date + dt.timedelta(hours=1))
            ical_event.add("DTSTAMP", event.date)
            ical_event.add("SUMMARY", f"{event.title} [{society_name}]")
            description = event.subtitle or event.info or ""
            if description.strip():
                ical_event.add("DESCRIPTION", f"Details: {description}")
            ical_event.add("URL", event.event_url)
            ical_event.add("CLASS", "PUBLIC")
            calendar.add_component(ical_event)

    return calendar.to_ical()


@rubric_router.get("/search/societies")
async def search_rubric_societies(
    rubric_api: Annotated[RubricAPI, Depends(get_rubric_api)],
    query: Annotated[str, Query()] = "",
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    start = time.perf_counter()

    results = await rubric_api.search_societies(
        query=query,
        limit=limit,
        offset=offset,
        university_id=RUBRIC_UNIVERSITY_ID,
    )

    data = msgspec.json.encode(results)

    duration = time.perf_counter() - start
    metrics.REQUEST_LATENCY.labels(
        endpoint="/v3/rubric/search/societies", used_cache=None
    ).observe(duration)

    return Response(
        content=data,
        media_type="application/json",
    )


@rubric_router.get("/society/{society_id}")
async def get_rubric_society(
    rubric_api: Annotated[RubricAPI, Depends(get_rubric_api)],
    society_id: Annotated[int, Path()],
) -> Response:
    start = time.perf_counter()

    society = await rubric_api.get_society_landing_page(society_id)

    data = msgspec.json.encode(society)

    duration = time.perf_counter() - start
    metrics.REQUEST_LATENCY.labels(
        endpoint="/v3/rubric/society/:society_id", used_cache=None
    ).observe(duration)

    return Response(
        content=data,
        media_type="application/json",
    )


@rubric_router.get(
    "/events",
)
async def get_rubric_calendar_events(
    rubric_api: Annotated[RubricAPI, Depends(get_rubric_api)],
    society: Annotated[list[int], Query()] = [],
) -> Response:
    start = time.perf_counter()

    if not society:
        raise HTTPException(status_code=400, detail="No society(s) provided.")

    societies: dict[str, list[BasicEvent]] = collections.defaultdict(list)

    landing_pages = await asyncio.gather(
        *(rubric_api.get_society_landing_page(society_id) for society_id in society)
    )

    for landing_page in landing_pages:
        societies[landing_page.name].extend(landing_page.events)

    calendar = generate_rubric_ical_file(societies)

    duration = time.perf_counter() - start
    metrics.REQUEST_LATENCY.labels(
        endpoint="/v3/rubric/events", used_cache=None
    ).observe(duration)

    return Response(
        content=calendar,
        media_type="text/calendar",
    )
