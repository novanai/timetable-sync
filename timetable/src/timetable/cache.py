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

TIMETABLE_EXPIRY = dt.timedelta(hours=12)
"""How long cached timetables live."""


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
        model: T | list[T],
        expires_in: dt.timedelta | None = None,
    ) -> None:
        """Cache `data` under `key`.

        Parameters
        ----------
        key : str
            A unique identifier of the data being cached.
        model : msgspec.Struct
            The data model to cache.
        expires_in : datetime.timedelta | None, default: 1 day
            The time this data will expire in.
        """
        if expires_in is None:
            expires_in = dt.timedelta(days=1)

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
        """Get data stored under `key` from the cache.

        Parameters
        ----------
        key : str
            The unique key the data is stored under.
        model_type : type[PayloadModel]
            The type of the model.
        Returns
        -------
        PayloadModel
            The data, if found.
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
        await self._set(f"category:{category_type.value}", category)

    async def get_category(
        self, category_type: models.CategoryType, model_type: type[models.CategoryItemT]
    ) -> models.Category[models.CategoryItemT] | None:
        return await self._get(
            f"category:{category_type.value}", models.Category[model_type]
        )

    async def set_category_item(self, item: models.CategoryItem) -> None:
        await self._set(f"item:{item.identity}", item)

    async def get_category_item(self, item_id: UUID) -> models.CategoryItem | None:
        return await self._get(f"item:{item_id}", models.CategoryItem)

    async def set_category_item_timetable(
        self, timetable: models.CategoryItemTimetable
    ) -> None:
        await self._set(
            f"timetable:{timetable.identity}",
            timetable,
            expires_in=TIMETABLE_EXPIRY,
        )

    async def set_category_item_timetables(
        self, timetables: list[models.CategoryItemTimetable]
    ) -> None:
        """Cache multiple timetables in a single round trip."""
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

        await self.client.exec(batch, raise_on_error=False)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]

    async def get_category_item_timetable(
        self, item_id: UUID
    ) -> models.CategoryItemTimetable | None:
        return await self._get(f"timetable:{item_id}", models.CategoryItemTimetable)

    async def get_category_item_timetables(
        self, item_identities: list[UUID]
    ) -> list[models.CategoryItemTimetable | None]:
        """Fetch multiple cached timetables in a single round trip.

        Returns a list of decoded timetables (or `None`s) in the same
        order as `item_identities`.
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
