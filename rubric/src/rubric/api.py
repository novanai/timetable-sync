import json
import logging
from typing import TYPE_CHECKING, Any

from . import models
from .utils import (
    and_then,
    str_to_datetime,
    strip_html,
    to_bool,
    to_float,
    url_query_param,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    import aiohttp

logger = logging.getLogger(__name__)

type JsonDict = dict[str, Any]

DOMAIN = "{UNIVERSITY_DOMAIN}.hellorubric.com"
API_URL = "https://api.hellorubric.com"
SOCIETY_LANDING_ENDPOINT = "getSocietyLandingPage"
EVENT_DETAILS_ENDPOINT = (
    "https://appserver.getqpay.com:9090/AppServerSwapnil/event/details"
)
UNIFIED_SEARCH_ENDPOINT = "getUnifiedSearch"


class RubricAPIError(ValueError):
    """The API responded with ``success: false``.

    Attributes
    ----------
    endpoint
        The endpoint that was called.
    details
        The request payload sent for the failed call.
    error
        The error message from the API, preferring 'usererror' over 'error'.
    """

    def __init__(self, endpoint: str, details: JsonDict, error: str) -> None:
        super().__init__(error)
        self.endpoint = endpoint
        self.details = details
        self.error = error


def _parse_social_media(data: JsonDict) -> list[models.SocialMedia]:
    """Extract social media links from a payload using '{platform}url' keys.

    Parameters
    ----------
    data
        Any payload that may carry social links (search rows, society
        landing page top level).
    """
    return [
        models.SocialMedia(platform=platform, url=data[f"{platform}url"])
        for platform in models.SocialMediaPlatform
        if f"{platform}url" in data
    ]


def _parse_events(items: list[JsonDict]) -> list[models.BasicEvent]:
    """Parse a landing page 'Events' section.

    Parameters
    ----------
    items
        The raw section rows.
    """
    return [
        models.BasicEvent(
            id=event["eventid"],
            date=str_to_datetime(event["formatteddate"]),
            image_url=event["image"],
            title=event["title"],
            subtitle=event["subtitle"],
            event_url=event["destination"],
            info=event["info"],
            upcoming=to_bool(event["upcoming"]),
        )
        for event in items
    ]


def _parse_merchandise(items: list[JsonDict]) -> list[models.MerchandiseItem]:
    """Parse a landing page 'Merchandise' section.

    Parameters
    ----------
    items
        The raw section rows.
    """
    return [
        models.MerchandiseItem(
            # external-link items have no itemid
            id=item.get("itemid"),
            title=item["title"],
            subtitle=strip_html(item["subtitle"]),
            image_url=item["image"],
            item_url=item["destination"],
            info=item["info"],
            avg_rating=and_then(item.get("avg_rating"), to_float),
            review_count=and_then(item.get("reviewcount"), int),
            external_link=to_bool(item.get("externallink", False)),
            pre_order=item.get("preOrder", False),
        )
        for item in items
    ]


def _parse_searched_societies(
    items: list[JsonDict], page_base: str
) -> list[models.SearchedSociety]:
    """Parse 'societies' search results.

    Parameters
    ----------
    items
        The raw result rows.
    page_base
        Base URL the relative 'destination' fields resolve against.
    """
    return [
        models.SearchedSociety(
            id=int(item["societyid"]),
            name=item["title"],
            university=item["subtitle"],
            logo_url=item["image"],
            page_url=page_base + item["destination"],
            status=models.ClubStatus(item["clubStatus"]),
            is_union_item=item["isUnionItem"],
            social_media=_parse_social_media(item),
            avg_rating=and_then(item.get("societyAvgRating"), to_float),
        )
        for item in items
    ]


def _parse_searched_events(
    items: list[JsonDict], page_base: str
) -> list[models.SearchedEvent]:
    """Parse 'events' search results.

    Parameters
    ----------
    items
        The raw result rows.
    page_base
        Base URL the relative 'destination' fields resolve against.
    """
    return [
        models.SearchedEvent(
            # the search results carry no event id; it hides in the destination
            id=(
                int(eid)
                if (eid := url_query_param(item["destination"], "eid")) is not None
                else None
            ),
            name=item["title"],
            event_type=item["subtitle"],
            image_url=item["image"],
            page_url=page_base + item["destination"],
            price=item["info"],
            price_tag=item["priceTag"],
            sort_index=int(item["sortindex"]),
            society=models.BasicSociety(
                id=item["societyid"],
                name=item["societyname"],
                logo_url=item["societylogo"],
            ),
            is_union_item=item["isUnionItem"],
            avg_rating=and_then(item.get("societyAvgRating"), to_float),
        )
        for item in items
    ]


def _parse_memberships(items: list[JsonDict]) -> list[models.Membership]:
    """Parse a landing page 'Memberships' section.

    Parameters
    ----------
    items
        The raw section rows.
    """
    return [
        models.Membership(
            # external-link memberships have no typeid
            type_id=membership.get("typeid"),
            image_url=membership["image"],
            terms=and_then(membership.get("terms"), strip_html),
            title=membership["title"],
            subtitle=membership["subtitle"],
            description=membership.get("description"),
            membership_url=membership["destination"],
            info=membership["info"],
            avg_rating=and_then(membership.get("avg_rating"), to_float),
            review_count=and_then(membership.get("reviewcount"), int),
            external_link=to_bool(membership.get("externallink", False)),
        )
        for membership in items
    ]


def _parse_committee(items: list[JsonDict]) -> list[models.CommitteeMember]:
    """Parse a landing page 'Committee' section.

    Parameters
    ----------
    items
        The raw section rows.
    """
    return [
        models.CommitteeMember(
            image_url=member["image"],
            title=member["title"],
            subtitle=member["subtitle"],
            id=int(member["id"]),
        )
        for member in items
    ]


def _parse_news(items: list[JsonDict]) -> list[models.NewsItem]:
    """Parse a landing page 'News' section.

    Parameters
    ----------
    items
        The raw section rows.
    """
    return [
        models.NewsItem(
            sort_index=int(item["sortindex"]),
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
    """Parse a landing page 'Reviews' section.

    Parameters
    ----------
    items
        The raw section rows.
    """
    return [
        models.Review(
            sort_index=int(item["sortindex"]),
            avg_rating=float(item["avg_rating"]),
            review_count=int(item["reviewcount"]),
        )
        for item in items
    ]


def _parse_deals(items: list[JsonDict]) -> list[models.Deal]:
    """Parse a landing page 'Deals' section.

    Parameters
    ----------
    items
        The raw section rows.
    """
    return [
        models.Deal(
            sort_index=int(item["sortindex"]),  # arrives as a string on the wire
            image_url=item["image"],
            title=item["title"],
            subtitle=item["subtitle"],
            info=item.get("info"),
            destination=item.get("destination"),
            type=item["type"],
        )
        for item in items
    ]


def _parse_applications(items: list[JsonDict]) -> list[models.Application]:
    """Parse a 'Club Applications' or 'Student Applications' section.

    Parameters
    ----------
    items
        The raw section rows.
    """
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
    """Parse the ticket types out of an event's details payload.

    Parameters
    ----------
    details
        The 'eventDetails' block of an event payload.
    """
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
    """Parse the collaborator list out of an event payload.

    Parameters
    ----------
    items
        The raw 'collaboratorDetails' rows.
    """
    return [
        models.CollaboratorDetails(
            society=models.BasicSociety(
                id=collaborator["societyId"],
                name=collaborator["societyName"],
                logo_url=collaborator.get("logoUploaded"),
            ),
            domain=collaborator["domain"],
        )
        for collaborator in items
    ]


def _parse_event_details(details: JsonDict) -> models.EventDetails:
    """Parse the 'eventDetails' block of an event payload.

    Parameters
    ----------
    details
        The raw 'eventDetails' block.
    """
    return models.EventDetails(
        name=details["eventName"],
        start_time=str_to_datetime(details["eventTime"]),
        location=models.EventLocation(
            address=details["eventAddress"],
            latitude=and_then(details.get("eventLatitude"), to_float),
            longitude=and_then(details.get("eventLongitude"), to_float),
            country=details["country"],
        ),
        organiser=models.EventOrganiser(
            society=models.BasicSociety(
                id=details["societyId"],
                name=details["eventOrganizer"],
                logo_url=details.get("logoUrl"),
            ),
            user_id=details["eventOrganizerUserId"],
            email=details["societyEmail"],
            facebook_url=details.get("societyFacebook"),
        ),
        url=details["eventURL"],
        ticket_details=_parse_tickets(details),
        allow_guest_checkout=details["allowGuestCheckout"],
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
        terms=and_then(details.get("terms"), strip_html),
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
    """Async client for api.hellorubric.com.

    Parameters
    ----------
    aiohttp_client
        An :class:`aiohttp.ClientSession` to use for requests.
    university_domain
        The university's subdomain, e.g. ``'campus'`` for
        campus.hellorubric.com. Used to build page URLs for the society's
        university.
    """

    def __init__(
        self,
        aiohttp_client: "aiohttp.ClientSession",
        university_domain: str,
    ) -> None:
        self.session = aiohttp_client
        self.university_domain = university_domain

    @property
    def _page_base(self) -> str:
        """Base URL for building full page URLs from search destinations.

        Search destinations are relative ('/?s=2337', '/?eid=79367') and
        resolve on any university's domain, so use our own as the base.
        """
        return f"https://{DOMAIN.format(UNIVERSITY_DOMAIN=self.university_domain)}"

    async def _post(self, endpoint: str, details: JsonDict) -> JsonDict:
        """POST to the API and return the JSON response.

        Parameters
        ----------
        endpoint
            The API endpoint name or URL.
        details
            The request payload.

        Returns
        -------
        JsonDict
            The parsed JSON response.

        Raises
        ------
        RubricAPIError
            When the response has ``success: false``.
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
        """Fetch a society landing page.

        Parameters
        ----------
        society_id
            The id of the society to fetch.

        Returns
        -------
        Society
            The society's details, including all of its sections. Inactive
            societies return empty sections.

        Raises
        ------
        RubricAPIError
            When the API reports an error for this society.
        """
        data = await self._post(
            SOCIETY_LANDING_ENDPOINT,
            {
                "societyid": str(society_id),
                "domain": DOMAIN.format(UNIVERSITY_DOMAIN=self.university_domain),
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
            status=models.ClubStatus(data["clubStatus"]),
            club_type=data["club_type"],
            email_address=f"{data['societyemail']}@{data['emaildomain']}",
            social_media=_parse_social_media(data),
            created_in_year=int(data["society_created_date"]),
            description=and_then(data.get("description"), strip_html),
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
        """Fetch event details.

        Parameters
        ----------
        event_id
            The id of the event to fetch.

        Returns
        -------
        Event
            The event's details, ticket status, and collaborators.

        Raises
        ------
        RubricAPIError
            When the API reports an error for this event.
        """
        data = await self._post(
            EVENT_DETAILS_ENDPOINT,
            {"eventId": str(event_id)},
        )

        return models.Event(
            details=_parse_event_details(data["eventDetails"]),
            ticket_status=models.TicketStatus(data["ticketStatus"]),
            collaborator_details=_parse_collaborators(data["collaboratorDetails"]),
        )

    async def _search(
        self,
        desired_type: str,
        sort_type: str,
        *,
        query: str = "",
        limit: int = 10,
        offset: int = 0,
        sort_direction: str = "asc",
        state: str | None = None,
        university_id: int | None = None,
    ) -> JsonDict:
        """POST to the unified search endpoint.

        All six params are mandatory — the API rejects the call without them.

        Parameters
        ----------
        desired_type
            What to search: 'societies' or 'events'.
        sort_type
            The sort field: 'itemName' for societies, 'date' for events.
        query
            Search query (empty matches everything in context).
        limit
            Maximum number of results to return.
        offset
            Number of results to skip (for pagination).
        sort_direction
            'asc' or 'desc'.
        state
            Restrict the search to one state, e.g. 'Leinster'. Matched
            case-insensitively; unknown values are silently ignored and
            the default context is returned instead.
        university_id
            Restrict the search to one university. When omitted, the API picks
            a default region context (IP-geolocation based).

        Returns
        -------
        JsonDict
            The raw search payload.

        Raises
        ------
        RubricAPIError
            When the API reports an error.
        """
        details: JsonDict = {
            "firstCall": True,
            "sortType": sort_type,
            "desiredType": desired_type,
            "limit": limit,
            "offset": offset,
            "sortDirection": sort_direction,
            "searchQuery": query,
        }
        if state is not None:
            details["state"] = state
        if university_id is not None:
            details["selectedUniversityId"] = university_id
        return await self._post(UNIFIED_SEARCH_ENDPOINT, details)

    async def search_societies(
        self,
        *,
        query: str = "",
        limit: int = 10,
        offset: int = 0,
        sort_direction: str = "asc",
        state: str | None = None,
        university_id: int | None = None,
    ) -> models.SocietySearchResults:
        """Search societies across all universities.

        Parameters
        ----------
        query
            Search query (empty matches everything in context).
        limit
            Maximum number of results to return.
        offset
            Number of results to skip (for pagination).
        sort_direction
            'asc' or 'desc'.
        state
            Restrict the search to one state, e.g. 'Leinster'. Matched
            case-insensitively; unknown values are silently ignored and
            the default context is returned instead.
        university_id
            Restrict the search to one university. When omitted, the API picks
            a default region context (IP-geolocation based).

        Returns
        -------
        SocietySearchResults
            A page of society search hits.

        Raises
        ------
        RubricAPIError
            When the API reports an error.
        """
        data = await self._search(
            "societies",
            "itemName",
            query=query,
            limit=limit,
            offset=offset,
            sort_direction=sort_direction,
            state=state,
            university_id=university_id,
        )
        return models.SocietySearchResults(
            total=data["totalItemCount"],
            societies=_parse_searched_societies(data["results"], self._page_base),
        )

    async def search_events(
        self,
        *,
        query: str = "",
        limit: int = 10,
        offset: int = 0,
        sort_direction: str = "asc",
        state: str | None = None,
        university_id: int | None = None,
    ) -> models.EventSearchResults:
        """Search events across all universities.

        Parameters
        ----------
        query
            Search query (empty matches everything in context).
        limit
            Maximum number of results to return.
        offset
            Number of results to skip (for pagination).
        sort_direction
            'asc' or 'desc'.
        state
            Restrict the search to one state, e.g. 'Leinster'. Matched
            case-insensitively; unknown values are silently ignored and
            the default context is returned instead.
        university_id
            Restrict the search to one university. When omitted, the API picks
            a default region context (IP-geolocation based).

        Returns
        -------
        EventSearchResults
            A page of event search hits.

        Raises
        ------
        RubricAPIError
            When the API reports an error.
        """
        data = await self._search(
            "events",
            "date",
            query=query,
            limit=limit,
            offset=offset,
            sort_direction=sort_direction,
            state=state,
            university_id=university_id,
        )
        return models.EventSearchResults(
            total=data["totalItemCount"],
            events=_parse_searched_events(data["results"], self._page_base),
        )
