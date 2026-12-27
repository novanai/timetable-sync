from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from datetime import datetime


class ClubStatus(StrEnum):
    """Whether a society is currently active."""

    ACTIVE = "active"
    INACTIVE = "inactive"


@dataclass
class BasicSociety:
    """Society identity, as carried by search results.

    Attributes
    ----------
    id
        The society's id.
    name
        The society's name.
    logo_url
        URL of the society logo, if one has been uploaded.
    """

    id: int
    name: str
    logo_url: str | None


@dataclass
class Society(BasicSociety):
    """A society's landing page: identity plus all of its sections.

    Attributes
    ----------
    status
        Whether the society is active or inactive.
    club_type
        The society's category, e.g. 'Interest & Hobby'.
    email_address
        The society's contact email, assembled from its local part and
        domain.
    social_media
        Social media links the society has registered.
    created_in_year
        The year the society was created.
    description
        The society description with HTML stripped.
    events
        Events listed on the society page.
    merchandise
        Merchandise items.
    memberships
        Membership tiers.
    committee
        Committee members.
    news
        News items.
    reviews
        Ratings summary.
    deals
        Deals listed by the society.
    club_applications
        Club applications.
    student_applications
        Student applications.
    university
        The society's university.
    banner_url
        URL of the society banner image, if one has been uploaded.
    allow_external_bio_links
        Whether committee member bio links may point off-platform.
    show_ratings_reviews
        Whether the society displays ratings and reviews.
    """

    status: ClubStatus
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
    banner_url: str | None
    allow_external_bio_links: bool
    show_ratings_reviews: bool


class SocialMediaPlatform(StrEnum):
    """Social media platforms the API can carry links for."""

    DISCORD = "discord"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    TIKTOK = "tiktok"


@dataclass
class SocialMedia:
    """A single social media link.

    Attributes
    ----------
    platform
        The platform the link points to.
    url
        The link itself.
    """

    platform: SocialMediaPlatform
    url: str


@dataclass
class MerchandiseItem:
    """A merchandise item listed by a society.

    Attributes
    ----------
    id
        The item's id. ``None`` for external-link items, which have no id.
    title
        The item's name.
    subtitle
        A short description, with HTML stripped.
    image_url
        URL of the item image.
    item_url
        URL where the item can be purchased.
    info
        Extra free-form text from the society.
    avg_rating
        Average rating. ``None`` until the item has reviews.
    review_count
        Number of reviews. ``None`` until the item has reviews.
    external_link
        Whether the item links to an external store. Defaults to False.
    pre_order
        Whether the item is a pre-order. Defaults to False.
    """

    id: int | None
    title: str
    subtitle: str
    image_url: str
    item_url: str
    info: str
    avg_rating: float | None
    review_count: int | None
    external_link: bool
    pre_order: bool


@dataclass
class Membership:
    """A membership tier offered by a society.

    Attributes
    ----------
    type_id
        The tier's id. ``None`` for external-link memberships, which have
        no id.
    image_url
        URL of the membership image.
    terms
        Membership terms with HTML stripped.
    title
        The tier's name.
    subtitle
        A short description of the tier.
    description
        A longer description of the tier.
    membership_url
        URL where the membership can be purchased.
    info
        Extra free-form text from the society.
    avg_rating
        Average rating. ``None`` until the tier has reviews.
    review_count
        Number of reviews. ``None`` until the tier has reviews.
    external_link
        Whether the tier links to an external store. Defaults to False.
    """

    type_id: int | None
    image_url: str
    terms: str | None
    title: str
    subtitle: str
    description: str | None
    membership_url: str
    info: str
    avg_rating: float | None
    review_count: int | None
    external_link: bool


@dataclass
class CommitteeMember:
    """A member of a society's committee.

    Attributes
    ----------
    image_url
        URL of the member's photo.
    title
        The member's name.
    subtitle
        The member's committee role.
    id
        The member's id.
    """

    image_url: str
    title: str
    subtitle: str
    id: int


@dataclass
class NewsItem:
    """An item from a society's news section.

    Attributes
    ----------
    sort_index
        Display order on the page.
    image_url
        URL of the news image, if one was set.
    title
        The item's headline.
    subtitle
        The item's body text.
    destination
        URL the item links to, if any.
    info
        Extra free-form text, if any.
    updated
        The last-updated timestamp.
    """

    sort_index: int
    image_url: str | None
    title: str
    subtitle: str
    destination: str | None
    info: str | None
    updated: str | None


@dataclass
class Review:
    """A ratings summary shown on a society's page.

    Attributes
    ----------
    sort_index
        Display order on the page.
    avg_rating
        The average rating.
    review_count
        The number of reviews behind it.
    """

    sort_index: int
    avg_rating: float
    review_count: int


@dataclass
class Deal:
    """A deal listed by a society.

    Attributes
    ----------
    sort_index
        Display order on the page.
    image_url
        URL of the deal image.
    title
        The deal's name.
    subtitle
        A short description of the deal.
    info
        Extra free-form text, if any.
    destination
        URL the deal links to.
    type
        The deal's category, e.g. 'sponsor'.
    """

    sort_index: int
    image_url: str
    title: str
    subtitle: str
    info: str | None
    destination: str | None
    type: str


@dataclass
class Application:
    """An application form run by a society.

    Covers both club and student applications.

    Attributes
    ----------
    forms_id
        The form's id on the external forms service.
    stage
        The application stage, e.g. 'standard', 'affiliation',
        'grant_application'.
    destination
        URL the form lives at.
    title
        The application's name.
    type
        The application's category, e.g. 'General', 'Funding',
        'Affiliation'.
    updated
        The last-updated timestamp.
    club_login_required
        Whether applicants must log in with a club account.
    """

    forms_id: int
    stage: str
    destination: str
    title: str
    type: str
    updated: str
    club_login_required: bool


@dataclass
class University:
    """A university on the Rubric platform.

    Attributes
    ----------
    name
        The university's name.
    logo_url
        URL of the university logo, if one exists.
    """

    name: str
    logo_url: str | None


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


@dataclass
class BasicEvent:
    """An event summary, as listed on a society's landing page.

    Attributes
    ----------
    id
        The event's id.
    date
        When the event starts.
    image_url
        URL of the event image.
    title
        The event's name.
    subtitle
        A short description of the event.
    event_url
        URL of the event page.
    info
        Extra free-form text from the organiser.
    upcoming
        Whether the event is still upcoming.
    """

    id: int
    date: datetime
    image_url: str
    title: str
    subtitle: str
    event_url: str
    info: str
    upcoming: bool


@dataclass
class Event:
    """Full event details, as returned by :meth:`RubricAPI.get_event`.

    Attributes
    ----------
    details
        The event's own metadata: times, location, tickets, and so on.
    ticket_status
        Whether tickets are currently being sold.
    collaborator_details
        Societies collaborating on the event.
    """

    details: EventDetails
    ticket_status: TicketStatus
    collaborator_details: list[CollaboratorDetails]


@dataclass
class EventDetails:
    """The event metadata block of an :class:`Event`.

    Attributes
    ----------
    name
        The event's name.
    start_time
        When the event starts.
    location
        Where the event is held.
    organiser
        Who is organising the event.
    url
        URL of the event page.
    ticket_details
        The ticket types on sale for the event.
    allow_guest_checkout
        Whether guests can buy tickets without an account.
    draft
        Whether the event is still a draft.
    banner_url
        URL of the event banner image, if one was set.
    event_status
        Whether the event is online or offline.
    max_tickets_per_order
        How many tickets a single order may contain.
    max_tickets
        The overall ticket cap.
    tickets_reserved
        Tickets already reserved.
    seating
        Seating arrangement.
    seats_per_table
        Seats per table when seating is by table.
    max_tables
        Maximum number of tables.
    seating_type
        How seating is organised.
    background_colour
        The event page's background colour, if set.
    description
        The event description with HTML stripped.
    sale_start
        When ticket sales open.
    sale_end
        When ticket sales close.
    prevent_multiple_orders
        Whether buyers are limited to one order.
    prevent_marketplace_listings
        Whether resale via the marketplace is blocked.
    pending_union_approval
        Whether the event is awaiting student-union approval.
    ticketless
        Whether the event runs without tickets.
    terms
        Ticket terms with HTML stripped.
    id
        The event's id.
    """

    name: str
    start_time: datetime
    location: EventLocation
    organiser: EventOrganiser
    url: str
    ticket_details: list[TicketDetails]
    allow_guest_checkout: bool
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
    """Where an event is held.

    Attributes
    ----------
    address
        The street address.
    latitude
        Latitude, when provided.
    longitude
        Longitude, when provided.
    country
        The country code.
    """

    address: str
    latitude: float | None
    longitude: float | None
    country: str


@dataclass
class EventOrganiser:
    """The society behind an event.

    Attributes
    ----------
    society
        The organising society's identity.
    user_id
        The organiser's user id.
    email
        The society's contact email.
    facebook_url
        The society's Facebook URL. Only present on some events.
    """

    society: BasicSociety
    user_id: int
    email: str
    facebook_url: str | None


@dataclass
class TicketDetails:
    """A single ticket type on sale for an event.

    Attributes
    ----------
    type_id
        The ticket type's id.
    name
        The ticket type's name.
    amount
        The raw price amount.
    amount_pretty_print
        Price formatted for display.
    tickets_reserved
        Tickets already reserved for this type.
    tickets_possibly_available
        Tickets that may still be available.
    conditions
        Purchase conditions.
    sale_open
        Whether this type is currently on sale.
    sale_start
        When this type goes on sale.
    sale_end
        When this type stops being sold.
    """

    type_id: int
    name: str
    amount: int
    amount_pretty_print: str
    tickets_reserved: int
    tickets_possibly_available: int
    conditions: list[Any]
    sale_open: bool
    sale_start: datetime
    sale_end: datetime


@dataclass
class CollaboratorDetails:
    """A society collaborating on an event.

    Attributes
    ----------
    society
        The collaborating society's identity.
    domain
        The collaborating society's university domain.
    """

    society: BasicSociety
    domain: str


@dataclass
class SearchedSociety(BasicSociety):
    """A society hit from the unified search endpoint.

    Attributes
    ----------
    university
        The society's university.
    page_url
        Full URL of the society's page.
    status
        Whether the society is active or inactive. Inactive societies are
        invisible from the default search context.
    is_union_item
        Whether the society is a student-union item.
    social_media
        Social media links the society has registered.
    avg_rating
        Average society rating. Absent until a society has reviews.
    """

    university: str
    page_url: str
    status: ClubStatus
    is_union_item: bool
    social_media: list[SocialMedia]
    avg_rating: float | None


@dataclass
class SearchedEvent:
    """An event hit from the unified search endpoint.

    Attributes
    ----------
    id
        The event's id, extracted from ``page_url``.
    name
        The event's name.
    event_type
        The event's category, e.g. 'Sport/Competition'.
    image_url
        URL of the event image.
    page_url
        Full URL of the event page.
    price
        The ticket price: 'Free' or a range like
        '$6.36 - $9.50'.
    price_tag
        The wire's 'priceTag', e.g. 'Free'/'Paid'.
    sort_index
        Start time as epoch seconds.
    society
        The society running the event.
    is_union_item
        Whether the event belongs to a student-union society.
    avg_rating
        Average rating of the running society. Absent until it has
        reviews.
    """

    id: int | None
    name: str
    event_type: str
    image_url: str
    page_url: str
    price: str
    price_tag: str
    sort_index: int
    society: BasicSociety
    is_union_item: bool
    avg_rating: float | None


@dataclass
class SocietySearchResults:
    """A page of society search hits.

    Attributes
    ----------
    total
        Total number of societies matching in the current search context.
    societies
        The hits on this page.
    """

    total: int
    societies: list[SearchedSociety]


@dataclass
class EventSearchResults:
    """A page of event search hits.

    Attributes
    ----------
    total
        Total number of events matching in the current search context.
    events
        The hits on this page.
    """

    total: int
    events: list[SearchedEvent]
