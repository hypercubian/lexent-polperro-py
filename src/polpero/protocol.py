"""Gree UDP protocol implementation for device communication."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from polpero.const import DEFAULT_PORT, GENERIC_KEY, STATUS_COLUMNS
from polpero.crypto import decrypt, encrypt

logger = logging.getLogger(__name__)


def build_scan_packet() -> bytes:
    """Build a broadcast scan packet."""
    payload = json.dumps({"t": "scan"})
    return payload.encode("utf-8")


def build_bind_packet(mac: str) -> bytes:
    """Build a bind request packet for a specific device.

    Args:
        mac: The device MAC address.
    """
    inner = json.dumps({"t": "bind", "mac": mac, "uid": 0})
    pack = encrypt(inner, GENERIC_KEY)
    outer = json.dumps(
        {
            "t": "pack",
            "i": 1,
            "uid": 0,
            "cid": "app",
            "tcid": mac,
            "pack": pack,
        }
    )
    return outer.encode("utf-8")


def build_status_packet(mac: str, key: str) -> bytes:
    """Build a status request packet.

    Args:
        mac: The device MAC address.
        key: The device-specific encryption key.
    """
    inner = json.dumps({"t": "status", "cols": STATUS_COLUMNS, "mac": mac})
    pack = encrypt(inner, key)
    outer = json.dumps(
        {
            "t": "pack",
            "i": 0,
            "uid": 0,
            "cid": "app",
            "tcid": mac,
            "pack": pack,
        }
    )
    return outer.encode("utf-8")


def build_command_packet(
    mac: str, key: str, options: dict[str, int]
) -> bytes:
    """Build a command packet to set device properties.

    Args:
        mac: The device MAC address.
        key: The device-specific encryption key.
        options: Dict of property names to values.
    """
    opt = list(options.keys())
    p = list(options.values())
    inner = json.dumps({"t": "cmd", "opt": opt, "p": p, "mac": mac})
    pack = encrypt(inner, key)
    outer = json.dumps(
        {
            "t": "pack",
            "i": 0,
            "uid": 0,
            "cid": "app",
            "tcid": mac,
            "pack": pack,
        }
    )
    return outer.encode("utf-8")


def parse_response(data: bytes, key: str | None = None) -> dict[str, Any]:
    """Parse a response from the device, decrypting the inner pack.

    Args:
        data: Raw UDP response bytes.
        key: Decryption key. Uses GENERIC_KEY if None.

    Returns:
        Parsed inner payload as a dictionary.
    """
    outer = json.loads(data.decode("utf-8"))

    # Scan responses have the payload directly in the outer packet
    if outer.get("t") == "dev":
        return outer

    pack = outer.get("pack", "")
    decryption_key = key or GENERIC_KEY
    inner_json = decrypt(pack, decryption_key)
    return json.loads(inner_json)


class GreeProtocol(asyncio.DatagramProtocol):
    """Async UDP protocol handler for Gree device communication."""

    def __init__(self) -> None:
        self.transport: asyncio.DatagramTransport | None = None
        self._response_future: asyncio.Future[
            tuple[bytes, tuple[str, int]]
        ] | None = None

    def connection_made(
        self, transport: asyncio.BaseTransport
    ) -> None:
        self.transport = transport  # type: ignore[assignment]

    def datagram_received(
        self, data: bytes, addr: tuple[str, int]
    ) -> None:
        """Handle incoming UDP datagrams."""
        logger.debug("Received %d bytes from %s", len(data), addr)
        if self._response_future and not self._response_future.done():
            self._response_future.set_result((data, addr))

    def error_received(self, exc: Exception) -> None:
        logger.error("Protocol error: %s", exc)
        if self._response_future and not self._response_future.done():
            self._response_future.set_exception(exc)

    def connection_lost(self, exc: Exception | None) -> None:
        logger.debug("Connection lost: %s", exc)

    async def send_and_receive(
        self,
        data: bytes,
        addr: tuple[str, int],
        timeout: float,
    ) -> tuple[bytes, tuple[str, int]]:
        """Send a packet and wait for a response.

        Args:
            data: Packet bytes to send.
            addr: Target (host, port) tuple.
            timeout: Seconds to wait for response.

        Returns:
            Tuple of (response_bytes, sender_address).

        Raises:
            asyncio.TimeoutError: If no response within timeout.
        """
        if self.transport is None:
            raise RuntimeError("Transport not connected")

        loop = asyncio.get_running_loop()
        self._response_future = loop.create_future()
        self.transport.sendto(data, addr)

        try:
            return await asyncio.wait_for(
                self._response_future, timeout=timeout
            )
        finally:
            self._response_future = None

    async def send_broadcast(
        self,
        data: bytes,
        port: int = DEFAULT_PORT,
        timeout: float = 3.0,
    ) -> list[tuple[bytes, tuple[str, int]]]:
        """Broadcast a packet and collect all responses within timeout.

        Args:
            data: Packet bytes to broadcast.
            port: UDP port to broadcast on.
            timeout: Seconds to collect responses.

        Returns:
            List of (response_bytes, sender_address) tuples.
        """
        if self.transport is None:
            raise RuntimeError("Transport not connected")

        results: list[tuple[bytes, tuple[str, int]]] = []
        loop = asyncio.get_running_loop()

        self.transport.sendto(data, ("255.255.255.255", port))

        deadline = loop.time() + timeout
        while loop.time() < deadline:
            remaining = deadline - loop.time()
            if remaining <= 0:
                break
            self._response_future = loop.create_future()
            try:
                result = await asyncio.wait_for(
                    self._response_future, timeout=remaining
                )
                results.append(result)
            except asyncio.TimeoutError:
                break
            finally:
                self._response_future = None

        return results
