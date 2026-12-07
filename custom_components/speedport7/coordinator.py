"""Data coordinators for the Speedport 7 integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import Speedport7Client, Speedport7Error
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


@dataclass
class Speedport7Data:
    """Coordinators of one router."""

    fast: Speedport7Coordinator
    medium: Speedport7Coordinator
    slow: Speedport7Coordinator

    @property
    def all(self) -> tuple[Speedport7Coordinator, ...]:
        """Return all coordinators."""
        return (self.fast, self.medium, self.slow)

    def for_endpoint(self, endpoint: str) -> Speedport7Coordinator:
        """Return the coordinator that polls an endpoint."""
        return next(c for c in self.all if endpoint in c.endpoints)


type Speedport7ConfigEntry = ConfigEntry[Speedport7Data]


class Speedport7Coordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Poll a group of endpoints; data maps each endpoint to its payload."""

    config_entry: Speedport7ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: Speedport7ConfigEntry,
        client: Speedport7Client,
        name: str,
        endpoints: tuple[str, ...],
        interval: int,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {name}",
            update_interval=timedelta(seconds=interval),
        )
        self.client = client
        self.endpoints = endpoints
        self._failing: set[str] = set()

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        """Fetch the endpoints; only fail when none of them answers."""
        data: dict[str, dict[str, Any]] = {}
        errors: dict[str, Speedport7Error] = {}
        for endpoint in self.endpoints:
            try:
                data[endpoint] = await self.client.async_get(endpoint)
            except Speedport7Error as err:
                errors[endpoint] = err
        if not data:
            raise UpdateFailed("; ".join(str(err) for err in errors.values()))
        for endpoint in errors.keys() - self._failing:
            _LOGGER.warning("Endpoint not available: %s", errors[endpoint])
        for endpoint in self._failing - errors.keys():
            _LOGGER.info("Endpoint %s is available again", endpoint)
        self._failing = set(errors)
        return data
