"""High-level async client for the Polperro dehumidifier."""

from __future__ import annotations

import asyncio
import logging

from polpero.const import (
    BIND_TIMEOUT,
    COMMAND_TIMEOUT,
    DEFAULT_PORT,
    FanSpeed,
    Mode,
    PROP_CHILD_LOCK,
    PROP_FAN_SPEED,
    PROP_IONISER,
    PROP_LIGHT,
    PROP_MODE,
    PROP_POWER,
    PROP_TARGET_HUMIDITY,
    PROP_UVC,
)
from polpero.models import DeviceInfo, DeviceState
from polpero.protocol import (
    GreeProtocol,
    build_bind_packet,
    build_command_packet,
    build_status_packet,
    parse_response,
)

logger = logging.getLogger(__name__)


class PolperoClient:
    """Async client for controlling a Polperro dehumidifier.

    Usage::

        client = PolperoClient(host="192.168.1.100")
        await client.connect()
        state = await client.get_state()
        await client.set_power(True)
        await client.disconnect()
    """

    def __init__(
        self,
        host: str,
        port: int = DEFAULT_PORT,
        mac: str | None = None,
    ) -> None:
        self._host = host
        self._port = port
        self._mac = mac or ""
        self._key: str | None = None
        self._protocol: GreeProtocol | None = None
        self._transport: asyncio.DatagramTransport | None = None

    @property
    def host(self) -> str:
        """Device IP address."""
        return self._host

    @property
    def mac(self) -> str:
        """Device MAC address (available after connect)."""
        return self._mac

    @property
    def is_connected(self) -> bool:
        """Whether the client has an active binding with the device."""
        return self._key is not None

    @classmethod
    def from_device_info(cls, info: DeviceInfo) -> PolperoClient:
        """Create a client from a discovered DeviceInfo."""
        return cls(host=info.ip, port=info.port, mac=info.mac)

    async def connect(self) -> None:
        """Connect to the device and perform the bind handshake.

        Raises:
            ConnectionError: If binding fails.
            asyncio.TimeoutError: If the device does not respond.
        """
        loop = asyncio.get_running_loop()
        self._transport, protocol = await loop.create_datagram_endpoint(
            GreeProtocol,
            local_addr=("0.0.0.0", 0),
            allow_broadcast=True,
        )
        assert isinstance(protocol, GreeProtocol)
        self._protocol = protocol

        # If we don't know the MAC yet, do a scan first
        if not self._mac:
            await self._discover_mac()

        # Bind to get the device-specific key
        bind_data = build_bind_packet(self._mac)
        addr = (self._host, self._port)

        response_data, _ = await self._protocol.send_and_receive(
            bind_data, addr, timeout=BIND_TIMEOUT
        )

        inner = parse_response(response_data)
        if inner.get("t") != "bindok":
            raise ConnectionError(
                f"Bind failed: unexpected response type '{inner.get('t')}'"
            )

        self._key = inner["key"]
        logger.info(
            "Bound to device %s at %s", self._mac, self._host
        )

    async def _discover_mac(self) -> None:
        """Discover the device MAC by sending a scan to its IP."""
        from polpero.protocol import build_scan_packet

        if self._protocol is None:
            raise RuntimeError("Protocol not initialized")

        scan_data = build_scan_packet()
        addr = (self._host, self._port)

        response_data, _ = await self._protocol.send_and_receive(
            scan_data, addr, timeout=BIND_TIMEOUT
        )

        inner = parse_response(response_data)
        mac = inner.get("mac", "")
        if not mac:
            raise ConnectionError(
                f"Could not discover MAC for device at {self._host}"
            )
        self._mac = mac

    async def disconnect(self) -> None:
        """Close the UDP connection."""
        if self._transport:
            self._transport.close()
            self._transport = None
        self._protocol = None
        self._key = None

    async def get_state(self) -> DeviceState:
        """Read the current device state.

        Returns:
            Current DeviceState.

        Raises:
            RuntimeError: If not connected.
            asyncio.TimeoutError: If the device does not respond.
        """
        self._ensure_connected()
        assert self._protocol is not None
        assert self._key is not None

        status_data = build_status_packet(self._mac, self._key)
        addr = (self._host, self._port)

        response_data, _ = await self._protocol.send_and_receive(
            status_data, addr, timeout=COMMAND_TIMEOUT
        )

        inner = parse_response(response_data, self._key)
        return DeviceState.from_status_response(
            inner["cols"], inner["dat"]
        )

    async def send_command(self, options: dict[str, int]) -> None:
        """Send a raw command to the device.

        Args:
            options: Dict mapping property names to values.

        Raises:
            RuntimeError: If not connected.
            asyncio.TimeoutError: If the device does not respond.
        """
        self._ensure_connected()
        assert self._protocol is not None
        assert self._key is not None

        cmd_data = build_command_packet(self._mac, self._key, options)
        addr = (self._host, self._port)

        await self._protocol.send_and_receive(
            cmd_data, addr, timeout=COMMAND_TIMEOUT
        )

    async def set_power(self, on: bool) -> None:
        """Turn the device on or off."""
        await self.send_command({PROP_POWER: int(on)})

    async def set_mode(self, mode: Mode) -> None:
        """Set the operating mode."""
        await self.send_command({PROP_MODE: mode.value})

    async def set_target_humidity(self, humidity: int) -> None:
        """Set the target humidity (30-80%).

        Args:
            humidity: Target humidity percentage.

        Raises:
            ValueError: If humidity is out of range.
        """
        if not 30 <= humidity <= 80:
            raise ValueError(
                f"Target humidity must be 30-80, got {humidity}"
            )
        await self.send_command({PROP_TARGET_HUMIDITY: humidity})

    async def set_fan_speed(self, speed: FanSpeed) -> None:
        """Set the fan speed."""
        await self.send_command({PROP_FAN_SPEED: speed.value})

    async def set_uvc(self, enabled: bool) -> None:
        """Enable or disable the UVC sterilisation light."""
        await self.send_command({PROP_UVC: int(enabled)})

    async def set_ioniser(self, enabled: bool) -> None:
        """Enable or disable the ioniser."""
        await self.send_command({PROP_IONISER: int(enabled)})

    async def set_child_lock(self, enabled: bool) -> None:
        """Enable or disable the child lock."""
        await self.send_command({PROP_CHILD_LOCK: int(enabled)})

    async def set_light(self, enabled: bool) -> None:
        """Enable or disable the display light."""
        await self.send_command({PROP_LIGHT: int(enabled)})

    def _ensure_connected(self) -> None:
        """Raise if the client is not connected."""
        if self._key is None or self._protocol is None:
            raise RuntimeError(
                "Not connected. Call connect() first."
            )
