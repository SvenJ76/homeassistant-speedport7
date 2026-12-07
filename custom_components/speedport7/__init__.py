"""Speedport 7 integration."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import Speedport7Client, create_cookie_jar
from .const import (
    CONF_HOST,
    CONF_UPDATE_INTERVAL,
    DEFAULT_UPDATE_INTERVAL,
    FAST_ENDPOINTS,
    MEDIUM_ENDPOINTS,
    MEDIUM_INTERVAL,
    SLOW_ENDPOINTS,
    SLOW_INTERVAL,
)
from .coordinator import Speedport7ConfigEntry, Speedport7Coordinator, Speedport7Data

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: Speedport7ConfigEntry) -> bool:
    """Set up the integration from a config entry."""
    session = async_create_clientsession(hass, cookie_jar=create_cookie_jar())
    client = Speedport7Client(session, entry.data[CONF_HOST])
    fast_interval = int(
        entry.options.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL)
    )
    data = Speedport7Data(
        fast=Speedport7Coordinator(
            hass, entry, client, "status", FAST_ENDPOINTS, fast_interval
        ),
        medium=Speedport7Coordinator(
            hass, entry, client, "line", MEDIUM_ENDPOINTS, MEDIUM_INTERVAL
        ),
        slow=Speedport7Coordinator(
            hass, entry, client, "device", SLOW_ENDPOINTS, SLOW_INTERVAL
        ),
    )
    # Only an unreachable router blocks the setup. The other groups may fail;
    # their entities are then unavailable until the next poll succeeds.
    await data.fast.async_config_entry_first_refresh()
    await data.medium.async_refresh()
    await data.slow.async_refresh()

    entry.runtime_data = data
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: Speedport7ConfigEntry) -> bool:
    """Unload the integration."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload_entry(
    hass: HomeAssistant, entry: Speedport7ConfigEntry
) -> None:
    """Reload the integration after a change of its settings."""
    await hass.config_entries.async_reload(entry.entry_id)
