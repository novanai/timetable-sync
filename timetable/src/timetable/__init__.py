__version__ = "3.0.0"

import logging

from .api import API
from .cache import ValkeyCache
from .models import (
    ActivityType,
    BasicCategoryItem,
    Category,
    CategoryItem,
    CategoryItemTimetable,
    CategoryType,
    DeliveryType,
    DisplayEnum,
    Event,
    EventNameData,
    ExtraEventData,
    InvalidCodeError,
    Location,
    Semester,
)
from .types import is_str_list
from .utils import (
    calc_start_end_range,
    default_year_start_end_dates,
    parse_weeks,
    title_case,
    to_ics_file,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s %(asctime)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

__all__ = [
    "API",
    "ActivityType",
    "BasicCategoryItem",
    "Category",
    "CategoryItem",
    "CategoryItemTimetable",
    "CategoryType",
    "DeliveryType",
    "DisplayEnum",
    "Event",
    "EventNameData",
    "ExtraEventData",
    "InvalidCodeError",
    "Location",
    "Semester",
    "ValkeyCache",
    "calc_start_end_range",
    "default_year_start_end_dates",
    "is_str_list",
    "parse_weeks",
    "title_case",
    "to_ics_file",
]
