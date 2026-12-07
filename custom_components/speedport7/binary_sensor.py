"""Binary sensors for the Speedport 7 integration."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import parse_bool
from .const import EP_PPPOE, EP_STATUS, EP_TDG, EP_UPGRADE
from .coordinator import Speedport7ConfigEntry
from .entity import Speedport7Entity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class Speedport7BinaryDescription(BinarySensorEntityDescription):
    """Describe a binary sensor."""

    endpoint: str
    field: str


CONNECTIVITY = BinarySensorDeviceClass.CONNECTIVITY

DESCRIPTIONS: tuple[Speedport7BinaryDescription, ...] = (
    Speedport7BinaryDescription(
        key="internet",
        translation_key="internet",
        device_class=CONNECTIVITY,
        endpoint=EP_STATUS,
        field="internetStatus",
    ),
    Speedport7BinaryDescription(
        key="broadband",
        translation_key="broadband",
        device_class=CONNECTIVITY,
        endpoint=EP_STATUS,
        field="broadbandStatus",
    ),
    Speedport7BinaryDescription(
        key="pppoe",
        translation_key="pppoe",
        device_class=CONNECTIVITY,
        endpoint=EP_PPPOE,
        field="pppoe_status",
    ),
    Speedport7BinaryDescription(
        key="phone",
        translation_key="phone",
        device_class=CONNECTIVITY,
        endpoint=EP_STATUS,
        field="phoneStatus",
    ),
    Speedport7BinaryDescription(
        key="wlan",
        translation_key="wlan",
        icon="mdi:wifi",
        endpoint=EP_STATUS,
        field="wifiStatus",
    ),
    Speedport7BinaryDescription(
        key="lan",
        translation_key="lan",
        device_class=CONNECTIVITY,
        entity_registry_enabled_default=False,
        endpoint=EP_STATUS,
        field="lanStatus",
    ),
    Speedport7BinaryDescription(
        key="upgrade",
        translation_key="upgrade",
        device_class=BinarySensorDeviceClass.RUNNING,
        entity_category=EntityCategory.DIAGNOSTIC,
        endpoint=EP_UPGRADE,
        field="upgradeStatus",
    ),
    *(
        Speedport7BinaryDescription(
            key=f"lan_port_{port}",
            translation_key="lan_port",
            translation_placeholders={"port": str(port)},
            device_class=CONNECTIVITY,
            entity_category=EntityCategory.DIAGNOSTIC,
            endpoint=EP_TDG,
            field=f"devices_lan_socket{port}",
        )
        for port in range(1, 5)
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Speedport7ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    async_add_entities(
        Speedport7BinarySensor(entry, description, description.endpoint)
        for description in DESCRIPTIONS
    )


class Speedport7BinarySensor(Speedport7Entity, BinarySensorEntity):
    """Binary sensor of the router."""

    entity_description: Speedport7BinaryDescription

    @property
    def is_on(self) -> bool | None:
        """Return the state."""
        return parse_bool(self.payload.get(self.entity_description.field))
