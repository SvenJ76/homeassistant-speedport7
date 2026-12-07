"""Client and parsers for the Speedport 7 local status API.

This module must not import Home Assistant, so it can be tested on its own.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import json
import re
from typing import Any

import aiohttp

REQUEST_TIMEOUT = 15

_EMPTY = {"", "-", "n/a", "none", "null"}
_TRUE = {"up", "true", "connected"}
_RATE = re.compile(r"^\s*([\d.]+)\s*([kmg])bit/s\s*$", re.IGNORECASE)
_RATE_FACTOR = {"k": 0.001, "m": 1, "g": 1000}
_DURATION = re.compile(r"^\s*(?:(\d+)\s*d,\s*)?(\d+)H:(\d+)M\s*$", re.IGNORECASE)


class Speedport7Error(Exception):
    """Base class for errors of the router API."""


class Speedport7ConnectionError(Speedport7Error):
    """The router cannot be reached."""


class Speedport7ResponseError(Speedport7Error):
    """The router answered with something other than a JSON object."""


def create_cookie_jar() -> aiohttp.CookieJar:
    """Return a cookie jar that also accepts cookies from IP addresses.

    getTDGContent crashes on the router when the request carries no cookie.
    By default aiohttp drops cookies from hosts that are plain IP addresses.
    Must be called from within the event loop.
    """
    return aiohttp.CookieJar(unsafe=True)


class Speedport7Client:
    """Query the read-only status endpoints of a Speedport 7."""

    def __init__(self, session: aiohttp.ClientSession, host: str) -> None:
        """Initialize the client."""
        self._session = session
        self._base = f"http://{host}/api"
        self._lock = asyncio.Lock()

    async def async_get(self, endpoint: str) -> dict[str, Any]:
        """Return the payload of one endpoint, one request at a time."""
        async with self._lock:
            try:
                return await self._async_request(endpoint)
            except Speedport7ResponseError:
                # The failed answer may have set the cookie that was missing.
                try:
                    return await self._async_request(endpoint)
                except Speedport7ResponseError:
                    # Possibly a stale cookie: start afresh next time.
                    self._session.cookie_jar.clear()
                    raise

    async def _async_request(self, endpoint: str) -> dict[str, Any]:
        try:
            async with self._session.get(
                f"{self._base}/{endpoint}",
                headers={"Accept": "application/json"},
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as resp:
                resp.raise_for_status()
                text = await resp.text()
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise Speedport7ConnectionError(f"{endpoint}: {err!r}") from err
        try:
            payload = json.loads(text)
        except ValueError as err:
            # The router reports script crashes as HTML with status 200.
            raise Speedport7ResponseError(f"{endpoint}: no JSON") from err
        if not isinstance(payload, dict):
            raise Speedport7ResponseError(f"{endpoint}: no JSON object")
        return payload


def parse_text(value: Any) -> str | None:
    """Return a text value, or None for the router's placeholders."""
    if value is None:
        return None
    text = str(value).strip()
    return None if text.lower() in _EMPTY else text


def parse_bool(value: Any) -> bool | None:
    """Convert 'Up', 'true' or a real boolean; None when the key is missing."""
    if value is None:
        return None
    return str(value).strip().lower() in _TRUE


def parse_int(value: Any) -> int | None:
    """Convert a counter value."""
    try:
        return int(str(value).strip())
    except ValueError:
        return None


def parse_rate(value: Any) -> float | None:
    """Convert '116.799 Mbit/s' or '2.5 GBit/s' to Mbit/s."""
    if not (match := _RATE.match(str(value))):
        return None
    try:
        return round(float(match[1]) * _RATE_FACTOR[match[2].lower()], 3)
    except ValueError:
        return None


def parse_duration(value: Any) -> timedelta | None:
    """Convert '8 d, 7H:50M' to a timedelta."""
    if not (match := _DURATION.match(str(value))):
        return None
    return timedelta(
        days=int(match[1] or 0), hours=int(match[2]), minutes=int(match[3])
    )


def parse_timestamp(value: Any) -> datetime | None:
    """Convert '24.11.2026, 06:47' to a naive datetime in local time."""
    try:
        return datetime.strptime(str(value), "%d.%m.%Y, %H:%M")
    except ValueError:
        return None


def count_reachable(value: Any) -> int | None:
    """Count the reachable numbers in ',In_reach,In_reach'."""
    if value is None:
        return None
    return sum(part.strip() == "In_reach" for part in str(value).split(","))


def stable_timestamp(
    previous: datetime | None,
    new: datetime | None,
    tolerance: timedelta = timedelta(minutes=3),
) -> datetime | None:
    """Keep the previous value unless the new one really differs.

    Timestamps derived from minute-precise durations jitter on every poll.
    """
    if previous and new and abs(new - previous) <= tolerance:
        return previous
    return new
