"""Shared entity base for the Speedport 7 integration."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_HOST, DOMAIN, EP_DEVICE
from .coordinator import Speedport7ConfigEntry, Speedport7Coordinator


class Speedport7Entity(CoordinatorEntity[Speedport7Coordinator]):
    """Entity that shows a value of one endpoint."""

    _attr_has_entity_name = True

    def __init__(
        self,
        entry: Speedport7ConfigEntry,
        description: EntityDescription,
        endpoint: str,
    ) -> None:
        """Initialize the entity."""
        super().__init__(entry.runtime_data.for_endpoint(endpoint))
        self.entity_description = description
        self._endpoint = endpoint
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        device = (entry.runtime_data.slow.data or {}).get(EP_DEVICE, {})
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name="Speedport 7",
            manufacturer=device.get("vendor") or "Arcadyan",
            model=device.get("device_name") or "Speedport 7",
            model_id=device.get("model"),
            sw_version=device.get("swVersion"),
            serial_number=device.get("serialNum"),
            configuration_url=f"http://{entry.data[CONF_HOST]}",
        )

    @property
    def payload(self) -> dict[str, Any]:
        """Return the current payload of the endpoint."""
        return (self.coordinator.data or {}).get(self._endpoint, {})

    @property
    def available(self) -> bool:
        """Return whether the endpoint answered the last poll."""
        return super().available and self._endpoint in (self.coordinator.data or {})
