import datetime as dt  # noqa: TC003 - msgspec evaluates Struct annotations at runtime
import typing
from enum import StrEnum
from typing import Any, Protocol, Self

import msgspec

from .utils import (
    and_then,
    str_to_datetime,
    strip_html,
    to_bool,
    to_float,
    url_query_param,
)

T = typing.TypeVar("T", bound="PayloadModel")


class PayloadModel(Protocol):
    """Base payload protocol."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self: ...


class FromPayloadsMixin:
    @classmethod
    def from_payloads(cls: type[T], payloads: list[dict[str, Any]]) -> list[T]:
        return [cls.from_payload(p) for p in payloads]


class ClubStatus(StrEnum):
    """Whether a society is currently active."""

    ACTIVE = "active"
    INACTIVE = "inactive"


class SocialMediaPlatform(StrEnum):
    """Social media platforms the API can carry links for."""

    DISCORD = "discord"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    TIKTOK = "tiktok"


def _parse_social_media(payload: dict[str, Any]) -> list[SocialMedia]:
    """Extract social media links from a payload using '{platform}url' keys.

    Parameters
    ----------
    payload
        Any payload that may carry social links (search rows, society
        landing page top level).
    """
    return [
        SocialMedia(platform=platform, url=payload[f"{platform}url"])
        for platform in SocialMediaPlatform
        if f"{platform}url" in payload
    ]


class BasicSociety(msgspec.Struct):
    """Society identity, as carried by search results."""

    id: int
    """The society's id."""
    name: str
    """The society's name."""
    logo_url: str | None
    """URL of the society logo, if one has been uploaded."""


class Society(BasicSociety, msgspec.Struct):
    """A society's landing page: identity plus all of its sections."""

    status: ClubStatus
    """Whether the society is active or inactive."""
    club_type: str
    """The society's category, e.g. 'Interest & Hobby'."""
    email_address: str
    """The society's contact email, assembled from its local part and domain."""
    social_media: list[SocialMedia]
    """Social media links the society has registered."""
    created_in_year: int
    """The year the society was created."""
    description: str | None
    """The society description with HTML stripped."""
    events: list[BasicEvent]
    """Events listed on the society page."""
    merchandise: list[MerchandiseItem]
    """Merchandise items."""
    memberships: list[Membership]
    """Membership tiers."""
    committee: list[CommitteeMember]
    """Committee members."""
    news: list[NewsItem]
    """News items."""
    reviews: list[Review]
    """Ratings summary."""
    deals: list[Deal]
    """Deals listed by the society."""
    club_applications: list[Application]
    """Club applications."""
    student_applications: list[Application]
    """Student applications."""
    university: University
    """The society's university."""
    banner_url: str | None
    """URL of the society banner image, if one has been uploaded."""
    allow_external_bio_links: bool
    """Whether committee member bio links may point off-platform."""
    show_ratings_reviews: bool
    """Whether the society displays ratings and reviews."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        sections: dict[str, list[Any]] = {name: [] for name in _SECTION_MODELS}
        for section in payload["sections"]:
            model = _SECTION_MODELS.get(section["sectionname"])
            if model is not None:
                sections[section["sectionname"]].extend(
                    model.from_payloads(section["array"])
                )

        return cls(
            id=int(payload["societyid"]),
            name=payload["name"],
            logo_url=payload.get("logo_uploaded"),
            status=ClubStatus(payload["clubStatus"]),
            club_type=payload["club_type"],
            email_address=f"{payload['societyemail']}@{payload['emaildomain']}",
            social_media=_parse_social_media(payload),
            created_in_year=int(payload["society_created_date"]),
            description=and_then(payload.get("description"), strip_html),
            events=sections["Events"],
            merchandise=sections["Merchandise"],
            memberships=sections["Memberships"],
            committee=sections["Committee"],
            news=sections["News"],
            reviews=sections["Reviews"],
            deals=sections["Deals"],
            club_applications=sections["Club Applications"],
            student_applications=sections["Student Applications"],
            university=University(
                name=payload["uniname"],
                logo_url=payload.get("unilogo"),
            ),
            banner_url=payload.get("society_banner_image"),
            allow_external_bio_links=payload.get("allowExternalBioLinks", False),
            show_ratings_reviews=payload.get("showRatingsReviews", False),
        )


class SocialMedia(msgspec.Struct):
    """A single social media link."""

    platform: SocialMediaPlatform
    """The platform the link points to."""
    url: str
    """The link itself."""


class MerchandiseItem(FromPayloadsMixin, msgspec.Struct):
    """A merchandise item listed by a society."""

    id: int | None
    """The item's id. ``None`` for external-link items, which have no id."""
    title: str
    """The item's name."""
    subtitle: str
    """A short description, with HTML stripped."""
    image_url: str
    """URL of the item image."""
    item_url: str
    """URL where the item can be purchased."""
    info: str
    """Extra free-form text from the society."""
    avg_rating: float | None
    """Average rating. ``None`` until the item has reviews."""
    review_count: int | None
    """Number of reviews. ``None`` until the item has reviews."""
    external_link: bool
    """Whether the item links to an external store. Defaults to False."""
    pre_order: bool
    """Whether the item is a pre-order. Defaults to False."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            # external-link items have no itemid
            id=payload.get("itemid"),
            title=payload["title"],
            subtitle=strip_html(payload["subtitle"]),
            image_url=payload["image"],
            item_url=payload["destination"],
            info=payload["info"],
            avg_rating=and_then(payload.get("avg_rating"), to_float),
            review_count=and_then(payload.get("reviewcount"), int),
            external_link=to_bool(payload.get("externallink", False)),
            pre_order=payload.get("preOrder", False),
        )


class Membership(FromPayloadsMixin, msgspec.Struct):
    """A membership tier offered by a society."""

    type_id: int | None
    """The tier's id. ``None`` for external-link memberships, which have no id."""
    image_url: str
    """URL of the membership image."""
    terms: str | None
    """Membership terms with HTML stripped."""
    title: str
    """The tier's name."""
    subtitle: str
    """A short description of the tier."""
    description: str | None
    """A longer description of the tier."""
    membership_url: str
    """URL where the membership can be purchased."""
    info: str
    """Extra free-form text from the society."""
    avg_rating: float | None
    """Average rating. ``None`` until the tier has reviews."""
    review_count: int | None
    """Number of reviews. ``None`` until the tier has reviews."""
    external_link: bool
    """Whether the tier links to an external store. Defaults to False."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            # external-link memberships have no typeid
            type_id=payload.get("typeid"),
            image_url=payload["image"],
            terms=and_then(payload.get("terms"), strip_html),
            title=payload["title"],
            subtitle=payload["subtitle"],
            description=payload.get("description"),
            membership_url=payload["destination"],
            info=payload["info"],
            avg_rating=and_then(payload.get("avg_rating"), to_float),
            review_count=and_then(payload.get("reviewcount"), int),
            external_link=to_bool(payload.get("externallink", False)),
        )


class CommitteeMember(FromPayloadsMixin, msgspec.Struct):
    """A member of a society's committee."""

    image_url: str
    """URL of the member's photo."""
    title: str
    """The member's name."""
    subtitle: str
    """The member's committee role."""
    id: int
    """The member's id."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            image_url=payload["image"],
            title=payload["title"],
            subtitle=payload["subtitle"],
            id=int(payload["id"]),
        )


class NewsItem(FromPayloadsMixin, msgspec.Struct):
    """An item from a society's news section."""

    sort_index: int
    """Display order on the page."""
    image_url: str | None
    """URL of the news image, if one was set."""
    title: str
    """The item's headline."""
    subtitle: str
    """The item's body text."""
    destination: str | None
    """URL the item links to, if any."""
    info: str | None
    """Extra free-form text, if any."""
    updated: str | None
    """The last-updated timestamp."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            sort_index=int(payload["sortindex"]),
            image_url=payload.get("image"),
            title=payload["title"],
            subtitle=payload["subtitle"],
            destination=payload.get("destination"),
            info=payload.get("info"),
            updated=payload.get("updated"),
        )


class Review(FromPayloadsMixin, msgspec.Struct):
    """A ratings summary shown on a society's page."""

    sort_index: int
    """Display order on the page."""
    avg_rating: float
    """The average rating."""
    review_count: int
    """The number of reviews behind it."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            sort_index=int(payload["sortindex"]),
            avg_rating=float(payload["avg_rating"]),
            review_count=int(payload["reviewcount"]),
        )


class Deal(FromPayloadsMixin, msgspec.Struct):
    """A deal listed by a society."""

    sort_index: int
    """Display order on the page."""
    image_url: str
    """URL of the deal image."""
    title: str
    """The deal's name."""
    subtitle: str
    """The deal's description."""
    info: str | None
    """Extra free-form text, if any."""
    destination: str | None
    """URL the deal links to."""
    type: str
    """The deal's category, e.g. 'sponsor'."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            sort_index=int(payload["sortindex"]),  # arrives as a string on the wire
            image_url=payload["image"],
            title=payload["title"],
            subtitle=payload["subtitle"],
            info=payload.get("info"),
            destination=payload.get("destination"),
            type=payload["type"],
        )


class Application(FromPayloadsMixin, msgspec.Struct):
    """An application form run by a society.

    Covers both club and student applications.
    """

    forms_id: int
    """The form's id on the external forms service."""
    stage: str
    """The application stage, e.g. 'standard', 'affiliation', 'grant_application'."""
    destination: str
    """URL the form lives at."""
    title: str
    """The application's name."""
    type: str
    """The application's category, e.g. 'General', 'Funding', 'Affiliation'."""
    updated: str
    """The last-updated timestamp."""
    club_login_required: bool
    """Whether applicants must log in with a club account."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            forms_id=int(payload["forms_id"]),
            stage=payload["stage"],
            destination=payload["destination"],
            title=payload["title"],
            type=payload["type"],
            updated=payload["updated"],
            club_login_required=to_bool(payload["club_login_required"]),
        )


class University(msgspec.Struct):
    """A university on the Rubric platform."""

    name: str
    """The university's name."""
    logo_url: str | None
    """URL of the university logo, if one exists."""


class TicketStatus(StrEnum):
    """Whether event tickets are currently being sold."""

    AVAILABLE = "Available"
    OFFLINE = "Offline"


class EventStatus(StrEnum):
    """Whether the event itself is online or offline."""

    ONLINE = "Online"
    OFFLINE = "Offline"


class SeatingType(StrEnum):
    """How event seating is organised."""

    TABLE = "table"
    TEAM = "team"
    CABIN = "cabin"


class BasicEvent(FromPayloadsMixin, msgspec.Struct):
    """An event summary, as listed on a society's landing page."""

    id: int
    """The event's id."""
    date: dt.datetime
    """When the event starts."""
    image_url: str
    """URL of the event image."""
    title: str
    """The event's name."""
    subtitle: str
    """A short description of the event."""
    event_url: str
    """URL of the event page."""
    info: str
    """Extra free-form text from the organiser."""
    upcoming: bool
    """Whether the event is still upcoming."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            id=int(payload["eventid"]),
            date=str_to_datetime(payload["formatteddate"]),
            image_url=payload["image"],
            title=payload["title"],
            subtitle=payload["subtitle"],
            event_url=payload["destination"],
            info=payload["info"],
            upcoming=to_bool(payload["upcoming"]),
        )


class Event(msgspec.Struct):
    """Full event details, as returned by :meth:`RubricAPI.get_event`."""

    details: EventDetails
    """The event's own metadata: times, location, tickets, and so on."""
    ticket_status: TicketStatus
    """Whether tickets are currently being sold."""
    collaborator_details: list[CollaboratorDetails]
    """Societies collaborating on the event."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            details=EventDetails.from_payload(payload["eventDetails"]),
            ticket_status=TicketStatus(payload["ticketStatus"]),
            collaborator_details=CollaboratorDetails.from_payloads(
                payload["collaboratorDetails"]
            ),
        )


class EventDetails(FromPayloadsMixin, msgspec.Struct):
    """The event metadata block of an :class:`Event`."""

    name: str
    """The event's name."""
    start_time: dt.datetime
    """When the event starts."""
    location: EventLocation
    """Where the event is held."""
    organiser: EventOrganiser
    """Who is organising the event."""
    url: str
    """URL of the event page."""
    ticket_details: list[TicketDetails]
    """The ticket types on sale for the event."""
    allow_guest_checkout: bool
    """Whether guests can buy tickets without an account."""
    draft: bool
    """Whether the event is still a draft."""
    banner_url: str | None
    """URL of the event banner image, if one was set."""
    event_status: EventStatus
    """Whether the event is online or offline."""
    max_tickets_per_order: int
    """How many tickets a single order may contain."""
    max_tickets: int
    """The overall ticket cap."""
    tickets_reserved: int | None
    """Tickets already reserved."""
    seating: str | None
    """Seating arrangement."""
    seats_per_table: int
    """Seats per table when seating is by table."""
    max_tables: int
    """Maximum number of tables."""
    seating_type: SeatingType
    """How seating is organised."""
    background_colour: str | None
    """The event page's background colour, if set."""
    description: str
    """The event description with HTML stripped."""
    sale_start: dt.datetime
    """When ticket sales open."""
    sale_end: dt.datetime
    """When ticket sales close."""
    prevent_multiple_orders: bool
    """Whether buyers are limited to one order."""
    prevent_marketplace_listings: bool
    """Whether resale via the marketplace is blocked."""
    pending_union_approval: bool
    """Whether the event is awaiting student-union approval."""
    ticketless: bool
    """Whether the event runs without tickets."""
    terms: str | None
    """Ticket terms with HTML stripped."""
    id: int
    """The event's id."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            name=payload["eventName"],
            start_time=str_to_datetime(payload["eventTime"]),
            location=EventLocation(
                address=payload["eventAddress"],
                latitude=and_then(payload.get("eventLatitude"), to_float),
                longitude=and_then(payload.get("eventLongitude"), to_float),
                country=payload["country"],
            ),
            organiser=EventOrganiser(
                society=BasicSociety(
                    id=payload["societyId"],
                    name=payload["eventOrganizer"],
                    logo_url=payload.get("logoUrl"),
                ),
                user_id=payload["eventOrganizerUserId"],
                email=payload["societyEmail"],
                facebook_url=payload.get("societyFacebook"),
            ),
            url=payload["eventURL"],
            ticket_details=TicketDetails.from_payloads(
                payload.get("ticketTypeDetails", [])
            ),
            allow_guest_checkout=payload["allowGuestCheckout"],
            draft=payload["draft"],
            banner_url=payload.get("bannerImageURL"),
            event_status=EventStatus(payload["eventStatus"]),
            max_tickets_per_order=payload["maxPerOrder"],
            max_tickets=payload["maxTickets"],
            tickets_reserved=payload.get("ticketsReserved"),
            seating=payload.get("seating"),
            seats_per_table=payload["seatsPerTable"],
            max_tables=payload["maxTables"],
            seating_type=SeatingType(payload["seatingType"]),
            background_colour=payload.get("backgroundColor"),
            description=strip_html(payload["eventDescription"]),
            sale_start=str_to_datetime(payload["eventSaleStart"]),
            sale_end=str_to_datetime(payload["eventSaleEnd"]),
            prevent_multiple_orders=payload["preventMultipleOrders"],
            prevent_marketplace_listings=payload["preventMarketplaceListings"],
            pending_union_approval=payload["pending_union_approval"],
            ticketless=payload["ticketless"],
            terms=and_then(payload.get("terms"), strip_html),
            id=payload["eventId"],
        )


class EventLocation(msgspec.Struct):
    """Where an event is held."""

    address: str
    """The street address."""
    latitude: float | None
    """Latitude, when provided."""
    longitude: float | None
    """Longitude, when provided."""
    country: str
    """The country code."""


class EventOrganiser(msgspec.Struct):
    """The society behind an event."""

    society: BasicSociety
    """The organising society's identity."""
    user_id: int
    """The organiser's user id."""
    email: str
    """The society's contact email."""
    facebook_url: str | None
    """The society's Facebook URL. Only present on some events."""


class TicketDetails(FromPayloadsMixin, msgspec.Struct):
    """A single ticket type on sale for an event."""

    type_id: int
    """The ticket type's id."""
    name: str
    """The ticket type's name."""
    amount: int
    """The raw price amount."""
    amount_pretty_print: str
    """Price formatted for display."""
    tickets_reserved: int
    """Tickets already reserved for this type."""
    tickets_possibly_available: int
    """Tickets that may still be available."""
    conditions: list[Any]
    """Purchase conditions."""
    sale_open: bool
    """Whether this type is currently on sale."""
    sale_start: dt.datetime
    """When this type goes on sale."""
    sale_end: dt.datetime
    """When this type stops being sold."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            type_id=payload["typeId"],
            name=payload["name"],
            amount=payload["amount"],
            amount_pretty_print=payload["amountPrettyPrint"],
            tickets_reserved=payload["ticketsReserved"],
            tickets_possibly_available=payload["ticketsPossiblyAvailable"],
            conditions=payload["conditions"],
            sale_open=payload["ticketSaleOpen"],
            sale_start=str_to_datetime(payload["ticketSaleStart"]),
            sale_end=str_to_datetime(payload["ticketSaleEnd"]),
        )


class CollaboratorDetails(FromPayloadsMixin, msgspec.Struct):
    """A society collaborating on an event."""

    society: BasicSociety
    """The collaborating society's identity."""
    domain: str
    """The collaborating society's university domain."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        return cls(
            society=BasicSociety(
                id=payload["societyId"],
                name=payload["societyName"],
                logo_url=payload.get("logoUploaded"),
            ),
            domain=payload["domain"],
        )


class SearchedSociety(BasicSociety, msgspec.Struct):
    """A society hit from the unified search endpoint."""

    university: str
    """The society's university."""
    page_url: str
    """Full URL of the society's page."""
    status: ClubStatus
    """Whether the society is active or inactive. Inactive societies are invisible from the default search context."""
    is_union_item: bool
    """Whether the society is a student-union item."""
    social_media: list[SocialMedia]
    """Social media links the society has registered."""
    avg_rating: float | None
    """Average society rating. Absent until a society has reviews."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any], *, page_base: str) -> Self:
        return cls(
            id=int(payload["societyid"]),
            name=payload["title"],
            university=payload["subtitle"],
            logo_url=payload["image"],
            page_url=page_base + payload["destination"],
            status=ClubStatus(payload["clubStatus"]),
            is_union_item=payload["isUnionItem"],
            social_media=_parse_social_media(payload),
            avg_rating=and_then(payload.get("societyAvgRating"), to_float),
        )


class SearchedEvent(msgspec.Struct):
    """An event hit from the unified search endpoint."""

    id: int | None
    """The event's id, extracted from ``page_url``."""
    name: str
    """The event's name."""
    event_type: str
    """The event's category, e.g. 'Sport/Competition'."""
    image_url: str
    """URL of the event image."""
    page_url: str
    """Full URL of the event page."""
    price: str
    """The ticket price: 'Free' or a range like '$6.36 - $9.50'."""
    price_tag: str
    """The wire's 'priceTag', e.g. 'Free'/'Paid'."""
    sort_index: int
    """Start time as epoch seconds."""
    society: BasicSociety
    """The society running the event."""
    is_union_item: bool
    """Whether the event belongs to a student-union society."""
    avg_rating: float | None
    """Average rating of the running society. Absent until it has reviews."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any], *, page_base: str) -> Self:
        return cls(
            # the search results carry no event id; it hides in the destination
            id=(
                int(eid)
                if (eid := url_query_param(payload["destination"], "eid")) is not None
                else None
            ),
            name=payload["title"],
            event_type=payload["subtitle"],
            image_url=payload["image"],
            page_url=page_base + payload["destination"],
            price=payload["info"],
            price_tag=payload["priceTag"],
            sort_index=int(payload["sortindex"]),
            society=BasicSociety(
                id=payload["societyid"],
                name=payload["societyname"],
                logo_url=payload["societylogo"],
            ),
            is_union_item=payload["isUnionItem"],
            avg_rating=and_then(payload.get("societyAvgRating"), to_float),
        )


class SocietySearchResults(msgspec.Struct):
    """A page of society search hits."""

    total: int
    """Total number of societies matching in the current search context."""
    societies: list[SearchedSociety]
    """The hits on this page."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any], *, page_base: str) -> Self:
        return cls(
            total=payload["totalItemCount"],
            societies=[
                SearchedSociety.from_payload(row, page_base=page_base)
                for row in payload["results"]
            ],
        )


class EventSearchResults(msgspec.Struct):
    """A page of event search hits."""

    total: int
    """Total number of events matching in the current search context."""
    events: list[SearchedEvent]
    """The hits on this page."""

    @classmethod
    def from_payload(cls, payload: dict[str, Any], *, page_base: str) -> Self:
        return cls(
            total=payload["totalItemCount"],
            events=[
                SearchedEvent.from_payload(row, page_base=page_base)
                for row in payload["results"]
            ],
        )


_SECTION_MODELS: dict[str, type[FromPayloadsMixin]] = {
    "Events": BasicEvent,
    "Merchandise": MerchandiseItem,
    "Memberships": Membership,
    "Committee": CommitteeMember,
    "News": NewsItem,
    "Reviews": Review,
    "Deals": Deal,
    "Club Applications": Application,
    "Student Applications": Application,
}
