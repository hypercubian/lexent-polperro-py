"""High-level async client for the Polperro dehumidifier."""

from __future__ import annotations

import asyncio
import logging

from polperro.const import (
    BIND_TIMEOUT,
    COMMAND_TIMEOUT,
    DEFAULT_PORT,
    HUMIDITY_MAX,
    HUMIDITY_MIN,
    HUMIDITY_STEP,
    PROP_CHILD_LOCK,
    PROP_FAN_SPEED,
    PROP_IONISER,
    PROP_LIGHT,
    PROP_MODE,
    PROP_POWER,
    PROP_QUIET,
    PROP_SWING,
    PROP_TARGET_HUMIDITY,
    PROP_TURBO,
    PROP_UVC,
    STATUS_COLUMNS_EXTENDED,
    FanSpeed,
    Mode,
    humidity_to_dwet,
)
from polperro.models import DeviceInfo, DeviceState
from polperro.protocol import (
    GreeProtocol,
    build_bind_packet,
    build_command_packet,
    build_status_packet,
    parse_response,
)

logger = logging.getLogger(__name__)


class PolperroClient:
    """Async client for controlling a Polperro dehumidifier.

    Usage::

        client = PolperroClient(host="192.168.1.100")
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
    def from_device_info(cls, info: DeviceInfo) -> PolperroClient:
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
        logger.info("Bound to device %s at %s", self._mac, self._host)

    async def _discover_mac(self) -> None:
        """Discover the device MAC by sending a scan to its IP."""
        from polperro.protocol import build_scan_packet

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
            raise ConnectionError(f"Could not discover MAC for device at {self._host}")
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

        Queries both the official model 13805 columns and useful
        extra properties (ioniser, turbo, temperature).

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
        return DeviceState.from_status_response(inner["cols"], inner["dat"])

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

        await self._protocol.send_and_receive(cmd_data, addr, timeout=COMMAND_TIMEOUT)

    async def set_power(self, on: bool) -> None:
        """Turn the device on or off."""
        await self.send_command({PROP_POWER: int(on)})

    async def set_mode(self, mode: Mode) -> None:
        """Set the operating mode (Dmod)."""
        await self.send_command({PROP_MODE: mode.value})

    async def set_target_humidity(self, humidity: int) -> None:
        """Set the target humidity (30-80% in 5% steps).

        Args:
            humidity: Target humidity percentage (must be a multiple of 5).

        Raises:
            ValueError: If humidity is out of range or not a multiple of 5.
        """
        if not HUMIDITY_MIN <= humidity <= HUMIDITY_MAX:
            raise ValueError(
                f"Target humidity must be {HUMIDITY_MIN}-{HUMIDITY_MAX},"
                f" got {humidity}"
            )
        if humidity % HUMIDITY_STEP != 0:
            raise ValueError(
                f"Target humidity must be a multiple of"
                f" {HUMIDITY_STEP}, got {humidity}"
            )
        await self.send_command({PROP_TARGET_HUMIDITY: humidity_to_dwet(humidity)})

    async def set_fan_speed(self, speed: FanSpeed) -> None:
        """Set the fan speed."""
        await self.send_command({PROP_FAN_SPEED: speed.value})

    async def set_uvc(self, enabled: bool) -> None:
        """Enable or disable the UVC / Healthy toggle.

        Note: The physical Healthy button cycles UV/ION/UV+ION sub-states,
        but the protocol only exposes a single on/off toggle.
        """
        await self.send_command({PROP_UVC: int(enabled)})

    async def set_ioniser(self, enabled: bool) -> None:
        """Enable or disable the ioniser.

        Note: Settable via protocol but may not update the display
        (firmware limitation on V1.2.1).
        """
        await self.send_command({PROP_IONISER: int(enabled)})

    async def set_child_lock(self, enabled: bool) -> None:
        """Enable or disable the child lock."""
        await self.send_command({PROP_CHILD_LOCK: int(enabled)})

    async def set_light(self, enabled: bool) -> None:
        """Enable or disable the display light."""
        await self.send_command({PROP_LIGHT: int(enabled)})

    async def set_swing(self, enabled: bool) -> None:
        """Enable or disable the swing louver."""
        await self.send_command({PROP_SWING: int(enabled)})

    async def set_quiet(self, enabled: bool) -> None:
        """Enable or disable quiet/mute mode.

        The device uses 0=off, 2=on for the Quiet property.
        """
        await self.send_command({PROP_QUIET: 2 if enabled else 0})

    async def set_turbo(self, enabled: bool) -> None:
        """Enable or disable turbo mode."""
        await self.send_command({PROP_TURBO: int(enabled)})

    def _ensure_connected(self) -> None:
        """Raise if the client is not connected."""
        if self._key is None or self._protocol is None:
            raise RuntimeError("Not connected. Call connect() first.")
