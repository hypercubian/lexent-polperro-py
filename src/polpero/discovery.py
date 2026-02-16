"""Network discovery for Polperro devices."""

from __future__ import annotations

import asyncio
import json
import logging

from polpero.const import DEFAULT_PORT, DISCOVERY_TIMEOUT, GENERIC_KEY
from polpero.crypto import decrypt
from polpero.models import DeviceInfo
from polpero.protocol import GreeProtocol, build_scan_packet

logger = logging.getLogger(__name__)


async def discover_devices(
    timeout: float = DISCOVERY_TIMEOUT,
) -> list[DeviceInfo]:
    """Discover Gree-protocol devices on the local network.

    Sends a UDP broadcast scan and collects responses.

    Args:
        timeout: Seconds to wait for device responses.

    Returns:
        List of discovered devices.
    """
    loop = asyncio.get_running_loop()

    transport, protocol = await loop.create_datagram_endpoint(
        GreeProtocol,
        local_addr=("0.0.0.0", 0),
        allow_broadcast=True,
    )

    try:
        assert isinstance(protocol, GreeProtocol)
        scan_packet = build_scan_packet()
        responses = await protocol.send_broadcast(
            scan_packet, port=DEFAULT_PORT, timeout=timeout
        )

        devices: list[DeviceInfo] = []
        for data, (ip, port) in responses:
            try:
                outer = json.loads(data.decode("utf-8"))
                if outer.get("t") == "dev":
                    # Some devices send unencrypted scan responses
                    devices.append(
                        DeviceInfo.from_scan_response(outer, ip, port)
                    )
                elif "pack" in outer:
                    inner_json = decrypt(outer["pack"], GENERIC_KEY)
                    inner = json.loads(inner_json)
                    devices.append(
                        DeviceInfo.from_scan_response(inner, ip, port)
                    )
            except (json.JSONDecodeError, KeyError, ValueError):
                logger.warning(
                    "Failed to parse scan response from %s", ip
                )
                continue

        return devices
    finally:
        transport.close()
