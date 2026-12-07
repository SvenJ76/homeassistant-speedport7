"""Diagnostics for the Speedport 7 integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .coordinator import Speedport7ConfigEntry

TO_REDACT = {
    "broadband_pop",
    "gateway_address_ipv4",
    "gateway_address_ipv6",
    "gpon_serial_number",
    "ipAdd",
    "ipv6Prefix",
    "ipv6_address",
    "macAdd",
    "phone_numbers",
    "public_ipv4Address",
    "public_ipv6Address",
    "serialNum",
    "serial_number",
    "session_id",
    "wifi_ssid",
    "wlan24_ssid",
    "wlan5_ssid",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: Speedport7ConfigEntry
) -> dict[str, Any]:
    """Return the raw router answers without personal data."""
    return {
        "options": dict(entry.options),
        "coordinators": {
            coordinator.name: {
                "last_update_success": coordinator.last_update_success,
                "data": async_redact_data(coordinator.data or {}, TO_REDACT),
            }
            for coordinator in entry.runtime_data.all
        },
    }
