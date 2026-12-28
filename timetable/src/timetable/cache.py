import datetime as dt
import typing
lazy from uuid import UUID

import msgspec
from glide import (
    Batch,
    ExpirySet,
    ExpiryType,
    GlideClient,
    GlideClientConfiguration,
    NodeAddress,
    TEncodable,
)

from timetable import models

T = typing.TypeVar("T", bound=msgspec.Struct)

DEFAULT_EXPIRY = dt.timedelta(days=1)
TIMETABLE_EXPIRY = dt.timedelta(hours=12)


class ValkeyCache:
    """A simple caching implementation using Valkey."""

    def __init__(self, client: GlideClient) -> None:
        self.client = client

    @classmethod
    async def create(cls, host: str, port: int) -> typing.Self:
        """Create a `ValkeyCache` connected to the given host and port.

        Parameters
        ----------
        host : str
            The Valkey host.
        port : int
            The Valkey port.

        Returns
        -------
        ValkeyCache
            A connected cache.
        """
        addresses = [NodeAddress(host, port)]
        config = GlideClientConfiguration(addresses, request_timeout=500)
        client = await GlideClient.create(config)

        return cls(client)

    async def _set(
        self,
        key: str,
        model: T | list[T],
        expires_in: dt.timedelta | None = None,
    ) -> None:
        """Cache `model` under `key`.

        Parameters
        ----------
        key : str
            A unique identifier of the data being cached.
        model : T | list[T]
            The data model to cache.
        expires_in : datetime.timedelta | None, default None
            How long before this data expires. Defaults to 1 day.
        """
        if expires_in is None:
            expires_in = DEFAULT_EXPIRY

        await self.client.set(
            key,
            msgspec.msgpack.encode(model),
            expiry=ExpirySet(ExpiryType.SEC, expires_in),
        )

    @typing.overload
    async def _get(self, key: str, model_type: type[T]) -> T | None: ...

    @typing.overload
    async def _get(self, key: str, model_type: type[list[T]]) -> list[T] | None: ...

    async def _get(
        self, key: str, model_type: type[T] | type[list[T]]
    ) -> T | list[T] | None:
        """Get data stored under `key`.

        Parameters
        ----------
        key : str
            The unique key the data is stored under.
        model_type : type[T] | type[list[T]]
            The type to decode the data as.

        Returns
        -------
        T | list[T]
            The data, decoded as `model_type`.
        None
            If the data was not found.
        """
        data = await self.client.get(key)
        return (
            msgspec.msgpack.decode(data, type=model_type) if data is not None else None
        )

    async def set_category(
        self,
        category_type: models.CategoryType,
        category: models.Category[models.CategoryItem],
    ) -> None:
        """Cache `category` under its type.

        Parameters
        ----------
        category_type : models.CategoryType
            The category's type.
        category : models.Category[models.CategoryItem]
            The category to cache.
        """
        await self._set(f"category:{category_type.value}", category)

    async def get_category(
        self, category_type: models.CategoryType, model_type: type[models.CategoryItemT]
    ) -> models.Category[models.CategoryItemT] | None:
        """Get a cached category.

        Parameters
        ----------
        category_type : models.CategoryType
            The category's type.
        model_type : type[models.CategoryItemT]
            The item type to decode the category as.

        Returns
        -------
        models.Category[models.CategoryItemT]
            The cached category.
        None
            If the category was not cached.
        """
        return await self._get(
            f"category:{category_type.value}", models.Category[model_type]
        )

    async def set_category_item(self, item: models.CategoryItem) -> None:
        """Cache `item` under its identity.

        Parameters
        ----------
        item : models.CategoryItem
            The category item to cache.
        """
        await self._set(f"item:{item.identity}", item)

    async def get_category_item(self, item_id: UUID) -> models.CategoryItem | None:
        """Get a cached category item.

        Parameters
        ----------
        item_id : UUID
            The identity of the category item.

        Returns
        -------
        models.CategoryItem
            The cached category item.
        None
            If the item was not cached.
        """
        return await self._get(f"item:{item_id}", models.CategoryItem)

    async def set_category_item_timetable(
        self, timetable: models.CategoryItemTimetable
    ) -> None:
        """Cache `timetable` under its identity (12h expiry).

        Parameters
        ----------
        timetable : models.CategoryItemTimetable
            The timetable to cache.
        """
        await self._set(
            f"timetable:{timetable.identity}",
            timetable,
            expires_in=TIMETABLE_EXPIRY,
        )

    async def get_category_item_timetable(
        self, item_id: UUID
    ) -> models.CategoryItemTimetable | None:
        """Get a cached timetable.

        Parameters
        ----------
        item_id : UUID
            The identity of the category item the timetable is for.

        Returns
        -------
        models.CategoryItemTimetable
            The cached timetable.
        None
            If the timetable was not cached.
        """
        return await self._get(f"timetable:{item_id}", models.CategoryItemTimetable)

    async def set_category_item_timetables(
        self, timetables: list[models.CategoryItemTimetable]
    ) -> None:
        """Cache multiple timetables under their identities (12h expiry).

        Parameters
        ----------
        timetables : list[models.CategoryItemTimetable]
            The timetables to cache.
        """
        if not timetables:
            return

        expiry = ExpirySet(ExpiryType.SEC, TIMETABLE_EXPIRY)
        batch = Batch(is_atomic=False)
        for timetable in timetables:
            batch.set(
                f"timetable:{timetable.identity}",
                msgspec.msgpack.encode(timetable),
                expiry=expiry,
            )

        await self.client.exec(batch, raise_on_error=False)  # pyright: ignore[reportUnknownMemberType]

    async def get_category_item_timetables(
        self, item_identities: list[UUID]
    ) -> list[models.CategoryItemTimetable | None]:
        """Fetch multiple timetables by their identities.

        Parameters
        ----------
        item_identities : list[UUID]
            The identities of the category items the timetables are for.

        Returns
        -------
        list[models.CategoryItemTimetable | None]
            The cached timetables, in the same order as `item_identities`.
        """
        if not item_identities:
            return []

        keys: list[TEncodable] = [f"timetable:{item_id}" for item_id in item_identities]
        values = await self.client.mget(keys)
        return [
            None
            if data is None
            else msgspec.msgpack.decode(data, type=models.CategoryItemTimetable)
            for data in values
        ]
