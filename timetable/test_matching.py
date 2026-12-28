import asyncio
from src.api import API
from src.models import CategoryType, CategoryItem, BasicCategoryItem
import tqdm
import re
import time
from src import cache as cache_
from src import cns, utils

EVENT_NAME_REGEX = re.compile(
    r"(?P<modules_semester>[A-Z]{2,3}\d{4}(?:\/(?:[A-Z]{2,3}\d{4}|\d{2,4}))*(?:\[(?:1|2|1,2|2,3|3|3,1|TM|AY)\][A-Z]{2,3}\d{4})*\[(?:1|2|1,2|2,3|3|3,1|TM|AY)\])(?:(?P<delivery_type>OC|0C|AY|AS|ASY|SY|HY)\/)?(?:(?P<activity_type>[PLTWSE])\d{1,2})[^\/\n]*(?:\/(?P<group_number>\d{2}))?"
)

MODULES_SEMESTER_VERSION_1 = re.compile(
    r"^(?P<modules>(?:[A-Z]{2,3}\d{4}\/?)+)\[(?P<semester>1|2|1,2|2,3|3|3,1|TM|AY)\]$"
)

# NOTE: this will do a partial match on version 1, so you MUST match
# with version 1 first and only use version 2 if there were no matches
MODULES_SEMESTER_VERSION_2 = re.compile(
    r"(?P<module>[A-Z]{2,3}\d{4})\[(?P<semester>1|2|1,2|2,3|3|3,1|TM|AY)\]"
)

MODULES_SEMESTER_VERSION_3 = re.compile(
    r"^(?P<module>[A-Z]{2,3}\d{4}\/(?:\d{2}|\d{4}))\[(?P<semester>1|2|1,2|2,3|3|3,1|TM|AY)\]$"
)

EVENT_NAME_SUBSTITUTIONS: dict[str, str] = {
    " ": "",
    "//": "/",
    "(": "[",
    ")": "]",
    "{": "[",
    "}": "]",
    "]/": "]",
    "][": "]",
    "[[": "[",
    "]]": "]",
    "/]": "/",
    "[/": "/",
}

async def main():
    api = await API.create("localhost", 6379)

    courses = await api.get_category(CategoryType.PROGRAMMES_OF_STUDY) or await api.fetch_category(CategoryType.PROGRAMMES_OF_STUDY)

    # for course in tqdm.tqdm(courses.items):
    #     await api.fetch_category_items_timetables(
    #         CategoryType.PROGRAMMES_OF_STUDY,
    #         [course.identity]
    #     )
        
        # timetable[0].events[0].parsed_name_data[0].semester

    start = time.perf_counter()

    for course in tqdm.tqdm(courses.items):
        await api.get_category_item_timetable(course.identity)

    end = time.perf_counter()
    print(f"cache: {(end-start) * 1000}ms\navg:   {((end-start) / len(courses.items))*1000}ms")
        
def test_from_file():
    with open("./event_names_unique.txt", "r") as f:
        names = f.read().split("\n")

    module_semester: list[str] = []

    for name in names:
        name = name.upper()
        for original, substitution in EVENT_NAME_SUBSTITUTIONS.items():
            name = name.replace(original, substitution)

        matches: list[re.Match[str]] = []

        for match in EVENT_NAME_REGEX.finditer(name):
            matches.append(match)

            ms = match.group("modules_semester")

            ms_match = MODULES_SEMESTER_VERSION_1.match(ms)
            
            if ms_match:
                module_semester.append(f"{ms} | {str(ms_match)}")
                continue

            ms_matches = list(MODULES_SEMESTER_VERSION_2.finditer(ms))

            if ms_matches:
                module_semester.append(f"{ms} | {str(ms_matches)}")
                continue

            ms_match = MODULES_SEMESTER_VERSION_3.match(ms)

            if ms_match:
                module_semester.append(f"{ms} | {str(ms_match)}")
                continue

            if not ms_match or ms_matches:
                print(ms)

    with open("./module_semesters.txt", "w") as f:
        f.write("\n".join(module_semester))

async def test_new_models():
    api = await API.create("localhost", 6379)

    start = time.perf_counter()
    data = await api.get_category(CategoryType.PROGRAMMES_OF_STUDY, items_type=BasicCategoryItem, query="engineering")
    assert data is not None

    # data = await api.fetch_category(CategoryType.MODULES, items_type=BasicCategoryItem)
    # print(data.items[:20])

    # print(data.items)
    end = time.perf_counter()

    print(f"filtering took: {(end-start)*1000:.2f}ms")
    await api.session.close()

async def test_cns():
    valkey = await cache_.ValkeyCache.create("localhost", 6379)
    api = cns.API("https://clubsandsocs.jakefarrell.ie", valkey)


    # await api.fetch_group_events_activities_fixtures(cns.GroupType.CLUB, "basketball-ladies")
    data = await api.get_group_events_activities_fixtures("basketball-ladies")
    print(data)

    await api.session.close()

async def test_datetime():
    valkey = await cache_.ValkeyCache.create("localhost", 6379)

    api = API(valkey)

    data = await api.fetch_category_items_timetables(
        CategoryType.PROGRAMMES_OF_STUDY,
        ["0b5f2026-989f-0035-5e70-b86354e625a8"],
    )
    events = data[0].events
    
    # start = time.perf_counter()
    # utils.generate_ical_file(events)
    # end = time.perf_counter()

    # print(f"old: {(end-start) * 1000:.5f}ms")

    
    start = time.perf_counter()
    utils.to_ics_file(events)
    end = time.perf_counter()

    print(f"new: {(end-start) * 1000:.5f}ms")

    await api.session.close()

async def test_resolve():
    valkey = await cache_.ValkeyCache.create("localhost", 6379)

    api = API(valkey)


    d = await utils.resolve_to_category_items(
        {CategoryType.PROGRAMMES_OF_STUDY: ["0b5f2026-989f-0035-5e70-b86354e625a8", "comsci1"]},
        api,
    )

    print(d)

    await api.session.close()

asyncio.run(test_resolve())

# test_from_file()

# (?P<modules>[A-Z]{2,3}\d{4}(?:\/(?:[A-Z]{2,3}\d{4}|\d{2,4}))*(?:\[(?:1|2|1,2|2,3|3|3,1|TM|AY)\][A-Z]{2,3}\d{4})*\[(?:1|2|1,2|2,3|3|3,1|TM|AY)\])
