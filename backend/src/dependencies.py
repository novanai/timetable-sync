# ruff: noqa: TC002
from fastapi import Request
from rubric import RubricAPI
from timetable.api import API as TimetableAPI  # noqa: N811

RUBRIC_UNIVERSITY_ID = 541


async def get_timetable_api(request: Request) -> TimetableAPI:
    return request.app.state.timetable_api


async def get_rubric_api(request: Request) -> RubricAPI:
    return request.app.state.rubric_api
