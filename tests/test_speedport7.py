"""Tests against a fake router with anonymized answers of firmware 004.215.100.

The fake router listens on a plain IP address, like a real one set up by IP,
and crashes in getTDGContent when the request carries no cookie.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from aiohttp import web
from aiohttp.test_utils import TestServer
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.speedport7 import api
from custom_components.speedport7.const import DOMAIN
from custom_components.speedport7.diagnostics import async_get_config_entry_diagnostics
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    SOURCE_USER,
    ConfigEntryState,
)
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er

SERIAL = "000A0000000X000000000"
CRASH = "<html><body>\nTypeError: cannot read property 'length' of undefined<br/>"

ANSWERS = {
    "getRouterStatus": {
        "wifiStatus": False,
        "internetStatus": "Up",
        "wifi_ssid": "",
        "ipAdd": "203.0.113.10",
        "broadbandStatus": "Up",
        "partner_id": "telekom-de",
        "lanStatus": "true",
        "phoneStatus": "Up",
        "ipv6_address": "2001:db8::1",
        "device_name": "Speedport 7 Typ A",
        "model_name": "DT-HGW01A-ARC",
    },
    "getPPPOEInfo": {
        "pppoe_status": "Up",
        "pppoe_connection_status": "Connected",
        "alias": "erouter0",
        "last_status_change": "8 d, 8H:10M",
        "last_status_error": "ERROR_NONE",
        "session_id": "1",
    },
    "getWanType": {
        "DSL_link_status": "Up",
        "rx_signal_level": "N/A",
        "crcErrors": "4",
        "fecErrors": "19512",
        "attenuationDown": "1",
        "attenuationUp": "0",
        "powerDown": "54",
        "powerUp": "-8",
        "dsl_downstream": "116.799 Mbit/s",
        "dsl_upstream": "42.462 Mbit/s",
    },
    "getTDGContent": {
        "download_bandwidth": "109.942 Mbit/s",
        "upload_bandwidth": "39.969 Mbit/s",
        "broadband_pop": "TEST01",
        "wlan24_frequency_band": "6",
        "wlan24_ssid": "TestWLAN",
        "wlan24_devices": "0",
        "wlan5_frequency_band": "36",
        "wlan5_devices": "0",
        "devices_lan_socket1": "Down",
        "devices_lan_socket2": "Up",
        "devices_lan_socket3": "Up",
        "devices_lan_socket4": "Up",
        "devices_lan_socket1_speed": "-",
        "devices_lan_socket2_speed": "1 GBit/s",
        "devices_lan_socket3_speed": "1 GBit/s",
        "devices_lan_socket4_speed": "2.5 GBit/s",
    },
    "getNetworkInfo": {
        "ipv6Prefix": "2001:db8::/64",
        "gateway_address_ipv4": "203.0.113.1",
        "primary_dns": "2001:db8::53",
        "secondary_dns": "2001:db8::54",
    },
    "getEUTelephoneInfo": {
        "registered_phone_numbers": 3,
        "phone_numbers": ",*111,*222,*333",
        "phone_numbers_reach": ",In_reach,In_reach,In_reach",
    },
    "getDeviceInfo": {
        "serialNum": SERIAL,
        "vendor": "Arcadyan",
        "model": "DT-HGW01A-ARC",
        "device_name": "Speedport 7 Typ A",
        "uptime": "13 d, 4H:28M",
        "lastRebootTimeStamp": "24.11.2026, 06:47",
        "swVersion": "004.215.100",
    },
    "getUpgradeStatus": {"upgradeStatus": False},
}


class FakeRouter:
    """Minimal router."""

    def __init__(self) -> None:
        self.cookie_from = "getRouterStatus"
        self.broken: set[str] = set()
        self.host = ""
        self.slow = asyncio.Event()
        self.slow.set()

    async def handle(self, request: web.Request) -> web.Response:
        name = request.match_info["name"]
        if name not in ("getRouterStatus", "getPPPOEInfo"):
            await self.slow.wait()
        if name in self.broken or (name == "getTDGContent" and not request.cookies):
            resp = web.Response(text=CRASH, content_type="text/html")
        else:
            resp = web.json_response(ANSWERS[name])
            # The real router sends this odd header.
            resp.headers["Content-Type"] = "text/html, application/json"
        if name == self.cookie_from:
            resp.set_cookie("SESSION", "x", httponly=True)
        return resp


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    """Allow custom integrations."""


@pytest.fixture
async def router(socket_enabled):
    """Run the fake router."""
    fake = FakeRouter()
    app = web.Application()
    app.router.add_get("/api/{name}", fake.handle)
    server = TestServer(app, host="127.0.0.1")
    await server.start_server()
    fake.host = f"127.0.0.1:{server.port}"
    yield fake
    await server.close()


async def _setup(hass, router) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=SERIAL, data={"host": router.host})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=router.slow.is_set())
    return entry


def _state(hass, entry, platform, key):
    entity_id = er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{entry.entry_id}_{key}"
    )
    assert entity_id, key
    state = hass.states.get(entity_id)
    return state.state if state else None


@pytest.mark.parametrize("cookie_from", ["getRouterStatus", "getTDGContent"])
async def test_all_values_by_ip(hass, router, cookie_from) -> None:
    """All values arrive, whichever answer sets the cookie."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    router.cookie_from = cookie_from
    entry = await _setup(hass, router)
    assert entry.state is ConfigEntryState.LOADED
    expected = {
        "sync_down": "116.799",
        "sync_up": "42.462",
        "bandwidth_down": "109.942",
        "crc_errors": "4",
        "fec_errors": "19512",
        "lan_port_4_speed": "2500.0",
        "lan_port_1_speed": "unknown",
        "phone_numbers": "3",
        "phone_numbers_reachable": "3",
        "firmware": "004.215.100",
        "wan_ip": "203.0.113.10",
        "pppoe_error": "ERROR_NONE",
        "last_reboot": "2026-11-24T05:47:00+00:00",
    }
    for key, value in expected.items():
        assert _state(hass, entry, "sensor", key) == value, key
    for key, value in {
        "internet": "on",
        "broadband": "on",
        "pppoe": "on",
        "phone": "on",
        "wlan": "off",
        "upgrade": "off",
        "lan_port_1": "off",
        "lan_port_4": "on",
    }.items():
        assert _state(hass, entry, "binary_sensor", key) == value, key
    # Disabled by default
    assert _state(hass, entry, "sensor", "gateway") is None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_fast_start(hass, router) -> None:
    """The status is there before the slow answers; a reload does not hang."""
    router.slow.clear()
    entry = await _setup(hass, router)
    assert entry.state is ConfigEntryState.LOADED
    assert _state(hass, entry, "binary_sensor", "internet") == "on"
    assert _state(hass, entry, "sensor", "sync_down") == "unavailable"
    assert await hass.config_entries.async_reload(entry.entry_id)
    router.slow.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _state(hass, entry, "sensor", "sync_down") == "116.799"
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.sw_version == "004.215.100"
    assert device.model == "Speedport 7 Typ A"
    assert await hass.config_entries.async_reload(entry.entry_id)
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.sw_version == "004.215.100"


async def test_one_broken_endpoint(hass, router) -> None:
    """A crashing endpoint only takes down its own entities."""
    router.broken.add("getTDGContent")
    entry = await _setup(hass, router)
    assert entry.state is ConfigEntryState.LOADED
    assert _state(hass, entry, "sensor", "bandwidth_down") == "unavailable"
    assert _state(hass, entry, "sensor", "sync_down") == "116.799"
    router.broken.clear()
    await entry.runtime_data.fast.async_refresh()
    await entry.runtime_data.medium.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, entry, "sensor", "bandwidth_down") == "109.942"


async def test_whole_groups_broken(hass, router) -> None:
    """Setup works even when only the status answers."""
    router.broken |= ANSWERS.keys() - {"getRouterStatus"}
    entry = await _setup(hass, router)
    assert entry.state is ConfigEntryState.LOADED
    assert _state(hass, entry, "binary_sensor", "internet") == "on"
    assert _state(hass, entry, "sensor", "firmware") == "unavailable"


async def test_router_unreachable(hass, router) -> None:
    """Setup is retried while the router is down."""
    router.host = "127.0.0.1:1"
    entry = await _setup(hass, router)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_config_flow(hass, router) -> None:
    """Set up by IP, reject a duplicate, change the options."""
    flow = hass.config_entries.flow
    result = await flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data={"host": "127.0.0.1:1"}
    )
    assert result["errors"] == {"base": "cannot_connect"}
    result = await flow.async_configure(
        result["flow_id"], {"host": f"http://{router.host}/"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"host": router.host}
    entry = result["result"]
    assert entry.unique_id == SERIAL
    await hass.async_block_till_done()

    result = await flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data={"host": router.host}
    )
    assert result["reason"] == "already_configured"

    result = await flow.async_init(
        DOMAIN,
        context={"source": SOURCE_RECONFIGURE, "entry_id": entry.entry_id},
    )
    result = await flow.async_configure(result["flow_id"], {"host": router.host})
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"update_interval": "120"}
    )
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.fast.update_interval == timedelta(seconds=120)


async def test_diagnostics_redacted(hass, router) -> None:
    """The diagnostics contain no personal data."""
    entry = await _setup(hass, router)
    text = str(await async_get_config_entry_diagnostics(hass, entry))
    assert "116.799" in text
    for secret in (SERIAL, "203.0.113", "2001:db8::1", "*111", "TestWLAN"):
        assert secret not in text


def test_parsers() -> None:
    """Parsers cope with the router's placeholders."""
    assert api.parse_rate("2.5 GBit/s") == 2500
    assert api.parse_rate("-") is None
    assert api.parse_rate(None) is None
    assert api.parse_duration("8 d, 7H:50M") == timedelta(days=8, hours=7, minutes=50)
    assert api.parse_duration("0H:5M") == timedelta(minutes=5)
    assert api.parse_duration("-") is None
    assert api.parse_bool("true") is True
    assert api.parse_bool(False) is False
    assert api.parse_bool(None) is None
    assert api.parse_int("N/A") is None
    assert api.parse_text("N/A") is None
    assert api.parse_timestamp("-") is None
    assert api.count_reachable(",In_reach,-") == 1
    now = datetime(2026, 12, 7, tzinfo=UTC)
    assert api.stable_timestamp(now, now + timedelta(minutes=1)) == now
    later = now + timedelta(hours=1)
    assert api.stable_timestamp(now, later) == later
