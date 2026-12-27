import datetime as dt
import hashlib
import typing
from typing import Any

import msgspec
from glide import (
    ExpirySet,
    ExpiryType,
    GlideClient,
    GlideClientConfiguration,
    NodeAddress,
)

from . import models

T = typing.TypeVar("T", bound=msgspec.Struct)

RUBRIC_EXPIRY = dt.timedelta(hours=12)
"""How long cached rubric responses live."""


def search_cache_key(details: dict[str, Any]) -> str:
    """Build a cache key for a unified-search request payload.

    Parameters
    ----------
    details
        The request payload sent to the unified search endpoint.

    Returns
    -------
    str
        A stable cache key hashing the payload.
    """
    digest = hashlib.blake2s(msgspec.json.encode(details)).hexdigest()
    return f"rubric:search:{digest}"


class ValkeyCache:
    """A simple caching implementation using Valkey."""

    def __init__(self, client: GlideClient) -> None:
        self.client = client

    @classmethod
    async def create(cls, host: str, port: int) -> typing.Self:
        addresses = [NodeAddress(host, port)]
        config = GlideClientConfiguration(addresses, request_timeout=500)
        client = await GlideClient.create(config)

        return cls(client)

    async def _set(
        self,
        key: str,
        model: msgspec.Struct,
        expires_in: dt.timedelta | None = None,
    ) -> None:
        """Cache `data` under `key`.

        Parameters
        ----------
        key : str
            A unique identifier of the data being cached.
        model : msgspec.Struct
            The data model to cache.
        expires_in : datetime.timedelta | None, default: 12 hours
            The time this data will expire in.
        """
        if expires_in is None:
            expires_in = RUBRIC_EXPIRY

        await self.client.set(
            key,
            msgspec.msgpack.encode(model),
            expiry=ExpirySet(ExpiryType.SEC, expires_in),
        )

    async def _get(self, key: str, model_type: type[T]) -> T | None:
        """Get data stored under `key` from the cache.

        Parameters
        ----------
        key : str
            The unique key the data is stored under.
        model_type : type[T]
            The type of the model.

        Returns
        -------
        T
            The data, if found.
        None
            If the data was not found.
        """
        data = await self.client.get(key)
        return (
            msgspec.msgpack.decode(data, type=model_type) if data is not None else None
        )

    async def get_society(self, society_id: int) -> models.Society | None:
        """Get a cached society landing page.

        Parameters
        ----------
        society_id : int
            The id of the society.
        """
        return await self._get(f"rubric:society:{society_id}", models.Society)

    async def set_society(self, society: models.Society) -> None:
        """Cache a society landing page.

        Parameters
        ----------
        society : models.Society
            The society to cache.
        """
        await self._set(f"rubric:society:{society.id}", society)

    async def get_event(self, event_id: int) -> models.Event | None:
        """Get a cached event.

        Parameters
        ----------
        event_id : int
            The id of the event.
        """
        return await self._get(f"rubric:event:{event_id}", models.Event)

    async def set_event(self, event: models.Event) -> None:
        """Cache an event.

        Parameters
        ----------
        event : models.Event
            The event to cache.
        """
        await self._set(f"rubric:event:{event.details.id}", event)

    @typing.overload
    async def get_search_results(
        self, cache_key: str, model_type: type[models.SocietySearchResults]
    ) -> models.SocietySearchResults | None: ...

    @typing.overload
    async def get_search_results(
        self, cache_key: str, model_type: type[models.EventSearchResults]
    ) -> models.EventSearchResults | None: ...

    async def get_search_results(
        self, cache_key: str, model_type: type[msgspec.Struct]
    ) -> msgspec.Struct | None:
        """Get cached unified-search results.

        Parameters
        ----------
        cache_key : str
            The key built by `search_cache_key`.
        model_type : type[T]
            The results model, e.g. `models.SocietySearchResults`.
        """
        return await self._get(cache_key, model_type)

    async def set_search_results(self, cache_key: str, results: msgspec.Struct) -> None:
        """Cache unified-search results.

        Parameters
        ----------
        cache_key : str
            The key built by `search_cache_key`.
        results : T
            The search results to cache.
        """
        await self._set(cache_key, results)
