import json
import logging
from typing import TYPE_CHECKING, Any

import aiohttp

from . import models
from .utils import str_to_datetime, strip_html, to_bool, to_float_or_none

if TYPE_CHECKING:
    from collections.abc import Callable

logger = logging.getLogger(__name__)

type JsonDict = dict[str, Any]

UNIVERSITY_DOMAIN = "dcustudentlife"
DOMAIN = f"{UNIVERSITY_DOMAIN}.hellorubric.com"
API_URL = "https://api.hellorubric.com"
SOCIETY_LANDING_ENDPOINT = "getSocietyLandingPage"
EVENT_DETAILS_ENDPOINT = (
    "https://appserver.getqpay.com:9090/AppServerSwapnil/event/details"
)


class RubricAPIError(ValueError):
    """The API responded with `success: false`."""

    def __init__(self, endpoint: str, details: dict[str, str], error: str) -> None:
        super().__init__(error)
        self.endpoint = endpoint
        self.details = details
        self.error = error


def _parse_social_media(data: JsonDict) -> list[models.SocialMedia]:
    return [
        models.SocialMedia(platform=platform, url=data[f"{platform}url"])
        for platform in models.SocialMediaPlatform
        if f"{platform}url" in data
    ]


def _parse_events(items: list[JsonDict]) -> list[models.BasicEvent]:
    return [
        models.BasicEvent(
            id=event["eventid"],
            date=str_to_datetime(event["formatteddate"]),
            image_url=event["image"],
            title=event["title"],
            subtitle=event["subtitle"],
            event_url=event["destination"],
            info=event["info"],
        )
        for event in items
    ]


def _parse_merchandise(items: list[JsonDict]) -> list[models.MerchandiseItem]:
    return [
        models.MerchandiseItem(
            # external-link items have no itemid
            id=item.get("itemid"),
            title=item["title"],
            subtitle=strip_html(item["subtitle"]),
            image_url=item["image"],
            item_url=item["destination"],
            info=item["info"],
            pre_order=item.get("preOrder", False),
        )
        for item in items
    ]


def _parse_memberships(items: list[JsonDict]) -> list[models.Membership]:
    return [
        models.Membership(
            # external-link memberships have no typeid
            type_id=membership.get("typeid"),
            image_url=membership["image"],
            terms=(
                strip_html(t) if (t := membership.get("terms")) is not None else None
            ),
            title=membership["title"],
            subtitle=membership["subtitle"],
            description=membership.get("description"),
            membership_url=membership["destination"],
            info=membership["info"],
        )
        for membership in items
    ]


def _parse_committee(items: list[JsonDict]) -> list[models.CommitteeMember]:
    return [
        models.CommitteeMember(
            image_url=member["image"],
            title=member["title"],
            subtitle=member["subtitle"],
            id=int(member["id"]),
            iscircle=to_bool(member.get("iscircle", False)),
        )
        for member in items
    ]


def _parse_news(items: list[JsonDict]) -> list[models.NewsItem]:
    return [
        models.NewsItem(
            sortindex=item["sortindex"],
            image_url=item.get("image"),
            title=item["title"],
            subtitle=item["subtitle"],
            destination=item.get("destination"),
            info=item.get("info"),
            updated=item.get("updated"),
        )
        for item in items
    ]


def _parse_reviews(items: list[JsonDict]) -> list[models.Review]:
    return [
        models.Review(
            sortindex=item["sortindex"],
            avg_rating=float(item["avg_rating"]),
            reviewcount=int(item["reviewcount"]),
        )
        for item in items
    ]


def _parse_deals(items: list[JsonDict]) -> list[models.Deal]:
    return [
        models.Deal(
            sortindex=item["sortindex"],
            image_url=item["image"],
            title=item["title"],
            subtitle=item["subtitle"],
            info=item.get("info"),
            type=item["type"],
        )
        for item in items
    ]


def _parse_applications(items: list[JsonDict]) -> list[models.Application]:
    return [
        models.Application(
            forms_id=int(item["forms_id"]),
            stage=item["stage"],
            destination=item["destination"],
            title=item["title"],
            type=item["type"],
            updated=item["updated"],
            club_login_required=to_bool(item["club_login_required"]),
        )
        for item in items
    ]


def _parse_tickets(details: JsonDict) -> list[models.TicketDetails]:
    return [
        models.TicketDetails(
            type_id=ticket["typeId"],
            name=ticket["name"],
            amount=ticket["amount"],
            amount_pretty_print=ticket["amountPrettyPrint"],
            tickets_reserved=ticket["ticketsReserved"],
            tickets_possibly_available=ticket["ticketsPossiblyAvailable"],
            conditions=ticket["conditions"],
            sale_open=ticket["ticketSaleOpen"],
            sale_start=str_to_datetime(ticket["ticketSaleStart"]),
            sale_end=str_to_datetime(ticket["ticketSaleEnd"]),
        )
        for ticket in details.get("ticketTypeDetails", [])
    ]


def _parse_collaborators(items: list[JsonDict]) -> list[models.CollaboratorDetails]:
    return [
        models.CollaboratorDetails(
            society_name=collaborator["societyName"],
            society_id=collaborator["societyId"],
            domain=collaborator["domain"],
        )
        for collaborator in items
    ]


def _parse_event_details(details: JsonDict) -> models.EventDetails:
    return models.EventDetails(
        name=details["eventName"],
        start_time=str_to_datetime(details["eventTime"]),
        location=models.EventLocation(
            address=details["eventAddress"],
            latitude=to_float_or_none(details.get("eventLatitude")),
            longitude=to_float_or_none(details.get("eventLongitude")),
            country=details["country"],
        ),
        organiser=models.EventOrganiser(
            name=details["eventOrganizer"],
            user_id=details["eventOrganizerUserId"],
            society_id=details["societyId"],
            society_email=details["societyEmail"],
            society_has_logo=details["societyHasLogo"],
            society_logo_url=details.get("logoUrl"),
        ),
        url=details["eventURL"],
        ticket_details=_parse_tickets(details),
        draft=details["draft"],
        banner_url=details.get("bannerImageURL"),
        event_status=models.EventStatus(details["eventStatus"]),
        max_tickets_per_order=details["maxPerOrder"],
        max_tickets=details["maxTickets"],
        tickets_reserved=details.get("ticketsReserved"),
        seating=details.get("seating"),
        seats_per_table=details["seatsPerTable"],
        max_tables=details["maxTables"],
        seating_type=models.SeatingType(details["seatingType"]),
        background_colour=details.get("backgroundColor"),
        description=strip_html(details["eventDescription"]),
        sale_start=str_to_datetime(details["eventSaleStart"]),
        sale_end=str_to_datetime(details["eventSaleEnd"]),
        prevent_multiple_orders=details["preventMultipleOrders"],
        prevent_marketplace_listings=details["preventMarketplaceListings"],
        pending_union_approval=details["pending_union_approval"],
        ticketless=details["ticketless"],
        terms=strip_html(t) if (t := details.get("terms")) is not None else None,
        id=details["eventId"],
    )


_SECTION_PARSERS: dict[str, Callable[[list[JsonDict]], list[Any]]] = {
    "Events": _parse_events,
    "Merchandise": _parse_merchandise,
    "Memberships": _parse_memberships,
    "Committee": _parse_committee,
    "News": _parse_news,
    "Reviews": _parse_reviews,
    "Deals": _parse_deals,
    "Club Applications": _parse_applications,
    "Student Applications": _parse_applications,
}


class RubricAPI:
    def __init__(self) -> None:
        self._session: aiohttp.ClientSession | None = None

    @property
    def session(self) -> aiohttp.ClientSession:
        """The `aiohttp.ClientSession` to use for API requests."""
        if not self._session:
            self._session = aiohttp.ClientSession()
        return self._session

    async def _post(self, endpoint: str, details: dict[str, str]) -> JsonDict:
        """POST to the API and return the JSON response.

        Raises RubricAPIError when the response has `success: false`.
        """
        async with self.session.post(
            API_URL,
            data={"details": json.dumps(details), "endpoint": endpoint},
        ) as r:
            r.raise_for_status()
            data = await r.json()

        if data.get("success") is False:
            error = data.get("usererror", data.get("error", "unknown"))
            raise RubricAPIError(endpoint, details, error)
        return data

    async def get_society_landing_page(self, society_id: int) -> models.Society:
        """Fetch a society landing page."""
        data = await self._post(
            SOCIETY_LANDING_ENDPOINT,
            {
                "societyid": str(society_id),
                "domain": DOMAIN,
            },
        )

        sections: dict[str, list[Any]] = {name: [] for name in _SECTION_PARSERS}
        for section in data["sections"]:
            parser = _SECTION_PARSERS.get(section["sectionname"])
            if parser is not None:
                sections[section["sectionname"]].extend(parser(section["array"]))

        return models.Society(
            id=int(data["societyid"]),
            name=data["name"],
            club_type=data["club_type"],
            email_address=f"{data['societyemail']}@{data['emaildomain']}",
            social_media=_parse_social_media(data),
            created_in_year=int(data["society_created_date"]),
            description=(
                strip_html(d) if (d := data.get("description")) is not None else None
            ),
            events=sections["Events"],
            merchandise=sections["Merchandise"],
            memberships=sections["Memberships"],
            committee=sections["Committee"],
            news=sections["News"],
            reviews=sections["Reviews"],
            deals=sections["Deals"],
            club_applications=sections["Club Applications"],
            student_applications=sections["Student Applications"],
            university=models.University(
                name=data["uniname"],
                logo_url=data.get("unilogo"),
            ),
            logo_url=data.get("logo_uploaded"),
            banner_url=data.get("society_banner_image"),
            allow_external_bio_links=data.get("allowExternalBioLinks", False),
            show_ratings_reviews=data.get("showRatingsReviews", False),
        )

    async def get_event(self, event_id: int) -> models.Event:
        """Fetch event details."""
        data = await self._post(
            EVENT_DETAILS_ENDPOINT,
            {"eventId": str(event_id)},
        )

        return models.Event(
            details=_parse_event_details(data["eventDetails"]),
            ticket_status=models.TicketStatus(data["ticketStatus"]),
            collaborator_details=_parse_collaborators(data["collaboratorDetails"]),
        )
