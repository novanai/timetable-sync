import logging
from typing import TYPE_CHECKING, Any

import msgspec

from . import models
from .cache import ValkeyCache, search_cache_key

if TYPE_CHECKING:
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
    cache
        An optional :class:`~rubric.cache.ValkeyCache`. When provided,
        responses are cached-aside: cache hits are served immediately, and
        misses are fetched, transformed into models, and stored before
        being returned.
    """

    def __init__(
        self,
        aiohttp_client: "aiohttp.ClientSession",
        university_domain: str,
        cache: ValkeyCache | None = None,
    ) -> None:
        self.session = aiohttp_client
        self.university_domain = university_domain
        self.cache = cache

    @property
    def _page_base(self) -> str:
        """Base URL for building full page URLs from search destinations.

        Search destinations are relative ('/?s=2337', '/?eid=79367') and
        resolve on any university's domain, so use our own as the base.
        """
        return f"https://{DOMAIN.format(UNIVERSITY_DOMAIN=self.university_domain)}"

    async def _post(self, endpoint: str, details: JsonDict) -> JsonDict:
        """POST to the API and return the decoded JSON response.

        Parameters
        ----------
        endpoint
            The API endpoint name or URL.
        details
            The request payload.

        Returns
        -------
        JsonDict
            The decoded JSON response.

        Raises
        ------
        RubricAPIError
            When the response has ``success: false``.
        """
        async with self.session.post(
            API_URL,
            data={
                "details": msgspec.json.encode(details).decode(),
                "endpoint": endpoint,
            },
        ) as r:
            r.raise_for_status()
            data = await r.json(loads=msgspec.json.decode)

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
        if self.cache is not None:
            cached = await self.cache.get_society(society_id)
            if cached is not None:
                return cached

        data = await self._post(
            SOCIETY_LANDING_ENDPOINT,
            {
                "societyid": str(society_id),
                "domain": DOMAIN.format(UNIVERSITY_DOMAIN=self.university_domain),
            },
        )

        society = models.Society.from_payload(data)

        if self.cache is not None:
            await self.cache.set_society(society)

        return society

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
        if self.cache is not None:
            cached = await self.cache.get_event(event_id)
            if cached is not None:
                return cached

        data = await self._post(
            EVENT_DETAILS_ENDPOINT,
            {"eventId": str(event_id)},
        )

        event = models.Event.from_payload(data)

        if self.cache is not None:
            await self.cache.set_event(event)

        return event

    def _search_details(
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
        """Build the request payload for the unified search endpoint.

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
            The request payload.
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
        return details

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
        details = self._search_details(
            "societies",
            "itemName",
            query=query,
            limit=limit,
            offset=offset,
            sort_direction=sort_direction,
            state=state,
            university_id=university_id,
        )

        if self.cache is not None:
            cached = await self.cache.get_search_results(
                search_cache_key(details), models.SocietySearchResults
            )
            if cached is not None:
                return cached

        data = await self._post(UNIFIED_SEARCH_ENDPOINT, details)
        results = models.SocietySearchResults.from_payload(
            data, page_base=self._page_base
        )

        if self.cache is not None:
            await self.cache.set_search_results(search_cache_key(details), results)

        return results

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
        details = self._search_details(
            "events",
            "date",
            query=query,
            limit=limit,
            offset=offset,
            sort_direction=sort_direction,
            state=state,
            university_id=university_id,
        )

        if self.cache is not None:
            cached = await self.cache.get_search_results(
                search_cache_key(details), models.EventSearchResults
            )
            if cached is not None:
                return cached

        data = await self._post(UNIFIED_SEARCH_ENDPOINT, details)
        results = models.EventSearchResults.from_payload(
            data, page_base=self._page_base
        )

        if self.cache is not None:
            await self.cache.set_search_results(search_cache_key(details), results)

        return results
