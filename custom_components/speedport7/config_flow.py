"""Config flow for the Speedport 7 integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import Speedport7Client, Speedport7Error, create_cookie_jar
from .const import (
    CONF_HOST,
    CONF_UPDATE_INTERVAL,
    DEFAULT_HOST,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    EP_DEVICE,
    UPDATE_INTERVAL_OPTIONS,
)

_LOGGER = logging.getLogger(__name__)


def _clean_host(value: str) -> str:
    """Accept a pasted URL as well as a plain host."""
    return value.strip().removeprefix("http://").removeprefix("https://").rstrip("/")


class Speedport7ConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the Speedport 7 configuration flow."""

    VERSION = 1

    async def _async_validate(self, host: str) -> tuple[str | None, dict[str, str]]:
        """Return the unique ID of the router, or the form errors."""
        session = async_create_clientsession(
            self.hass, auto_cleanup=False, cookie_jar=create_cookie_jar()
        )
        try:
            device = await Speedport7Client(session, host).async_get(EP_DEVICE)
        except Speedport7Error:
            return None, {"base": "cannot_connect"}
        except Exception:
            _LOGGER.exception("Unexpected error while connecting to the router")
            return None, {"base": "unknown"}
        finally:
            session.detach()
        return device.get("serialNum") or host, {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set up a router."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = _clean_host(user_input[CONF_HOST])
            unique_id, errors = await self._async_validate(host)
            if not errors:
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Speedport 7", data={CONF_HOST: host}
                )
        return self._show_form("user", user_input, DEFAULT_HOST, errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address of a router."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            host = _clean_host(user_input[CONF_HOST])
            unique_id, errors = await self._async_validate(host)
            if not errors:
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                # The update listener reloads the entry.
                self.hass.config_entries.async_update_entry(
                    entry, data={CONF_HOST: host}
                )
                return self.async_abort(reason="reconfigure_successful")
        return self._show_form("reconfigure", user_input, entry.data[CONF_HOST], errors)

    def _show_form(
        self,
        step_id: str,
        user_input: dict[str, Any] | None,
        default: str,
        errors: dict[str, str],
    ) -> ConfigFlowResult:
        host = user_input[CONF_HOST] if user_input else default
        return self.async_show_form(
            step_id=step_id,
            data_schema=vol.Schema({vol.Required(CONF_HOST, default=host): str}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return Speedport7OptionsFlow()


class Speedport7OptionsFlow(OptionsFlow):
    """Configure the polling interval of the connection status."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage integration options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        current = self.config_entry.options.get(
            CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL
        )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_UPDATE_INTERVAL, default=str(current)
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[str(value) for value in UPDATE_INTERVAL_OPTIONS],
                        translation_key="update_interval",
                    )
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
