"""Sensors for the Speedport 7 integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfDataRate
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .api import (
    count_reachable,
    parse_duration,
    parse_int,
    parse_rate,
    parse_text,
    parse_timestamp,
    stable_timestamp,
)
from .const import (
    EP_DEVICE,
    EP_NETWORK,
    EP_PHONE,
    EP_PPPOE,
    EP_STATUS,
    EP_TDG,
    EP_WAN,
)
from .coordinator import Speedport7ConfigEntry
from .entity import Speedport7Entity

PARALLEL_UPDATES = 0

DIAGNOSTIC = EntityCategory.DIAGNOSTIC
MEASUREMENT = SensorStateClass.MEASUREMENT


@dataclass(frozen=True, kw_only=True)
class Speedport7SensorDescription(SensorEntityDescription):
    """Describe a sensor."""

    endpoint: str
    value_fn: Callable[[dict[str, Any]], Any]


def _since(value: Any) -> datetime | None:
    """Convert a duration until now to the time it started."""
    if (duration := parse_duration(value)) is None:
        return None
    return dt_util.utcnow().replace(second=0, microsecond=0) - duration


def _last_reboot(payload: dict[str, Any]) -> datetime | None:
    """Return the restart time; some firmware versions only give the uptime."""
    if value := parse_timestamp(payload.get("lastRebootTimeStamp")):
        return dt_util.as_utc(value.replace(tzinfo=dt_util.get_default_time_zone()))
    return _since(payload.get("uptime"))


def _text(
    key: str, endpoint: str, field: str, icon: str, enabled: bool = True
) -> Speedport7SensorDescription:
    """Describe a diagnostic text sensor."""
    return Speedport7SensorDescription(
        key=key,
        translation_key=key,
        icon=icon,
        entity_category=DIAGNOSTIC,
        entity_registry_enabled_default=enabled,
        endpoint=endpoint,
        value_fn=lambda data: parse_text(data.get(field)),
    )


def _rate(
    key: str, endpoint: str, field: str, icon: str
) -> Speedport7SensorDescription:
    """Describe a data rate sensor."""
    return Speedport7SensorDescription(
        key=key,
        translation_key=key,
        icon=icon,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=MEASUREMENT,
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        suggested_display_precision=1,
        endpoint=endpoint,
        value_fn=lambda data: parse_rate(data.get(field)),
    )


def _number(
    key: str,
    endpoint: str,
    field: str,
    icon: str,
    *,
    state_class: SensorStateClass | None = MEASUREMENT,
    enabled: bool = True,
) -> Speedport7SensorDescription:
    """Describe a plain number sensor."""
    return Speedport7SensorDescription(
        key=key,
        translation_key=key,
        icon=icon,
        state_class=state_class,
        entity_category=DIAGNOSTIC,
        entity_registry_enabled_default=enabled,
        endpoint=endpoint,
        value_fn=lambda data: parse_int(data.get(field)),
    )


def _lan_speed(port: int) -> Speedport7SensorDescription:
    """Describe the link speed of a LAN port."""
    return Speedport7SensorDescription(
        key=f"lan_port_{port}_speed",
        translation_key="lan_port_speed",
        translation_placeholders={"port": str(port)},
        icon="mdi:ethernet",
        device_class=SensorDeviceClass.DATA_RATE,
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        suggested_display_precision=0,
        entity_category=DIAGNOSTIC,
        endpoint=EP_TDG,
        value_fn=lambda data: parse_rate(data.get(f"devices_lan_socket{port}_speed")),
    )


COUNTER = SensorStateClass.TOTAL_INCREASING

DESCRIPTIONS: tuple[Speedport7SensorDescription, ...] = (
    # Line
    _rate("sync_down", EP_WAN, "dsl_downstream", "mdi:download-network"),
    _rate("sync_up", EP_WAN, "dsl_upstream", "mdi:upload-network"),
    _rate("bandwidth_down", EP_TDG, "download_bandwidth", "mdi:download"),
    _rate("bandwidth_up", EP_TDG, "upload_bandwidth", "mdi:upload"),
    _number(
        "crc_errors",
        EP_WAN,
        "crcErrors",
        "mdi:alert-circle-outline",
        state_class=COUNTER,
    ),
    _number(
        "fec_errors",
        EP_WAN,
        "fecErrors",
        "mdi:alert-circle-check-outline",
        state_class=COUNTER,
    ),
    # Raw values: the router does not state their unit.
    _number("attenuation_down", EP_WAN, "attenuationDown", "mdi:signal", enabled=False),
    _number("attenuation_up", EP_WAN, "attenuationUp", "mdi:signal", enabled=False),
    _number("power_down", EP_WAN, "powerDown", "mdi:signal", enabled=False),
    _number("power_up", EP_WAN, "powerUp", "mdi:signal", enabled=False),
    _text("pop", EP_TDG, "broadband_pop", "mdi:office-building-marker", False),
    # Connection
    Speedport7SensorDescription(
        key="connection_change",
        translation_key="connection_change",
        device_class=SensorDeviceClass.TIMESTAMP,
        endpoint=EP_PPPOE,
        value_fn=lambda data: _since(data.get("last_status_change")),
    ),
    _text("pppoe_error", EP_PPPOE, "last_status_error", "mdi:lan-disconnect"),
    _text("wan_ip", EP_STATUS, "ipAdd", "mdi:ip-network"),
    _text("wan_ipv6", EP_STATUS, "ipv6_address", "mdi:ip-network", False),
    _text("ipv6_prefix", EP_NETWORK, "ipv6Prefix", "mdi:ip-network", False),
    _text("gateway", EP_NETWORK, "gateway_address_ipv4", "mdi:router", False),
    _text("dns_primary", EP_NETWORK, "primary_dns", "mdi:dns", False),
    _text("dns_secondary", EP_NETWORK, "secondary_dns", "mdi:dns", False),
    # LAN and WLAN
    *(_lan_speed(port) for port in range(1, 5)),
    _text("ssid", EP_TDG, "wlan24_ssid", "mdi:wifi", False),
    _number("wlan_24_devices", EP_TDG, "wlan24_devices", "mdi:wifi"),
    _number("wlan_5_devices", EP_TDG, "wlan5_devices", "mdi:wifi"),
    _number(
        "wlan_24_channel",
        EP_TDG,
        "wlan24_frequency_band",
        "mdi:wifi-cog",
        state_class=None,
        enabled=False,
    ),
    _number(
        "wlan_5_channel",
        EP_TDG,
        "wlan5_frequency_band",
        "mdi:wifi-cog",
        state_class=None,
        enabled=False,
    ),
    # Telephony: only counts, never the numbers themselves
    _number(
        "phone_numbers",
        EP_PHONE,
        "registered_phone_numbers",
        "mdi:phone",
        state_class=None,
    ),
    Speedport7SensorDescription(
        key="phone_numbers_reachable",
        translation_key="phone_numbers_reachable",
        icon="mdi:phone-check",
        entity_category=DIAGNOSTIC,
        endpoint=EP_PHONE,
        value_fn=lambda data: count_reachable(data.get("phone_numbers_reach")),
    ),
    # Device
    _text("firmware", EP_DEVICE, "swVersion", "mdi:router-network"),
    Speedport7SensorDescription(
        key="last_reboot",
        translation_key="last_reboot",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=DIAGNOSTIC,
        endpoint=EP_DEVICE,
        value_fn=_last_reboot,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Speedport7ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    async_add_entities(
        Speedport7Sensor(entry, description, description.endpoint)
        for description in DESCRIPTIONS
    )


class Speedport7Sensor(Speedport7Entity, SensorEntity):
    """Sensor of the router."""

    entity_description: Speedport7SensorDescription
    _last_timestamp: datetime | None = None

    @property
    def native_value(self) -> Any:
        """Return the state."""
        value = self.entity_description.value_fn(self.payload)
        if self.device_class == SensorDeviceClass.TIMESTAMP:
            value = self._last_timestamp = stable_timestamp(self._last_timestamp, value)
        return value
