from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from datetime import datetime


@dataclass
class Society:
    id: int
    name: str
    club_type: str
    email_address: str
    social_media: list[SocialMedia]
    created_in_year: int
    description: str | None
    events: list[BasicEvent]
    merchandise: list[MerchandiseItem]
    memberships: list[Membership]
    committee: list[CommitteeMember]
    news: list[NewsItem]
    reviews: list[Review]
    deals: list[Deal]
    club_applications: list[Application]
    student_applications: list[Application]
    university: University
    logo_url: str | None
    banner_url: str | None
    allow_external_bio_links: bool
    show_ratings_reviews: bool


class SocialMediaPlatform(StrEnum):
    DISCORD = "discord"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    TIKTOK = "tiktok"


@dataclass
class SocialMedia:
    platform: SocialMediaPlatform
    url: str


@dataclass
class BasicEvent:
    id: int
    date: datetime
    image_url: str
    title: str
    subtitle: str
    event_url: str
    info: str
    # no ticket data here; fetch it with get_event


@dataclass
class MerchandiseItem:
    id: int | None  # external-link items have no itemid
    title: str
    subtitle: str
    image_url: str
    item_url: str
    info: str
    # missing on some items; parser defaults to False
    pre_order: bool


@dataclass
class Membership:
    type_id: int | None  # external-link memberships have no typeid
    image_url: str
    terms: str | None  # only present on some societies
    title: str
    subtitle: str
    description: str | None
    membership_url: str
    info: str


@dataclass
class CommitteeMember:
    image_url: str
    title: str
    subtitle: str
    id: int
    iscircle: bool


@dataclass
class NewsItem:
    sortindex: int
    image_url: str | None
    title: str
    subtitle: str
    destination: str | None
    info: str | None
    updated: str | None


@dataclass
class Review:
    sortindex: int
    avg_rating: float
    reviewcount: int


@dataclass
class Deal:
    sortindex: int
    image_url: str
    title: str
    subtitle: str
    info: str | None
    type: str


@dataclass
class Application:
    forms_id: int
    stage: str
    destination: str
    title: str
    type: str
    updated: str
    club_login_required: bool


@dataclass
class University:
    name: str
    logo_url: str | None


class TicketStatus(StrEnum):
    AVAILABLE = "Available"
    OFFLINE = "Offline"


class EventStatus(StrEnum):
    ONLINE = "Online"
    OFFLINE = "Offline"


class SeatingType(StrEnum):
    TABLE = "table"
    TEAM = "team"
    CABIN = "cabin"


@dataclass
class Event:
    details: EventDetails
    ticket_status: TicketStatus
    collaborator_details: list[CollaboratorDetails]


@dataclass
class EventDetails:
    name: str
    start_time: datetime
    location: EventLocation
    organiser: EventOrganiser
    url: str
    ticket_details: list[TicketDetails]
    draft: bool
    banner_url: str | None
    event_status: EventStatus
    max_tickets_per_order: int
    max_tickets: int
    tickets_reserved: int | None
    seating: str | None
    seats_per_table: int
    max_tables: int
    seating_type: SeatingType
    background_colour: str | None
    description: str
    sale_start: datetime
    sale_end: datetime
    prevent_multiple_orders: bool
    prevent_marketplace_listings: bool
    pending_union_approval: bool
    ticketless: bool
    terms: str | None
    id: int


@dataclass
class EventLocation:
    address: str
    latitude: float | None
    longitude: float | None
    country: str


@dataclass
class EventOrganiser:
    name: str
    user_id: int
    society_id: int
    society_email: str
    society_has_logo: bool
    society_logo_url: str | None


@dataclass
class TicketDetails:
    type_id: int
    name: str
    amount: int
    amount_pretty_print: str
    tickets_reserved: int
    tickets_possibly_available: int
    conditions: list[Any]  # no samples yet
    sale_open: bool
    sale_start: datetime
    sale_end: datetime


@dataclass
class CollaboratorDetails:
    society_name: str
    society_id: int
    domain: str
