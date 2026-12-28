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
from .utils import (
    default_year_start_end_dates,
    is_str_list,
    parse_weeks,
    resolve_date_range,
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
    "default_year_start_end_dates",
    "is_str_list",
    "parse_weeks",
    "resolve_date_range",
    "title_case",
    "to_ics_file",
]
