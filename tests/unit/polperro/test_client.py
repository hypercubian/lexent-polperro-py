"""Tests for the PolperroClient."""

import pytest

from polperro.client import PolperroClient
from polperro.const import DEFAULT_PORT, FanSpeed, Mode
from polperro.models import DeviceInfo


class TestPolperroClientInit:
    def test_default_port(self) -> None:
        client = PolperroClient(host="192.168.1.100")
        assert client.host == "192.168.1.100"
        assert client.mac == ""
        assert client.is_connected is False

    def test_custom_port_and_mac(self) -> None:
        client = PolperroClient(host="10.0.0.1", port=8000, mac="aabbccddeeff")
        assert client.host == "10.0.0.1"
        assert client.mac == "aabbccddeeff"

    def test_from_device_info(self) -> None:
        info = DeviceInfo(
            mac="aabbccddeeff",
            name="Polperro",
            ip="192.168.1.50",
            port=DEFAULT_PORT,
            brand="lexent",
            model="polperro30",
            version="V1.0.0",
        )
        client = PolperroClient.from_device_info(info)
        assert client.host == "192.168.1.50"
        assert client.mac == "aabbccddeeff"


class TestPolperroClientValidation:
    def test_not_connected_raises_on_get_state(self) -> None:
        client = PolperroClient(host="192.168.1.100")
        with pytest.raises(RuntimeError, match="Not connected"):
            import asyncio

            asyncio.get_event_loop().run_until_complete(client.get_state())

    def test_not_connected_raises_on_send_command(self) -> None:
        client = PolperroClient(host="192.168.1.100")
        with pytest.raises(RuntimeError, match="Not connected"):
            import asyncio

            asyncio.get_event_loop().run_until_complete(client.send_command({"Pow": 1}))

    def test_set_target_humidity_out_of_range(self) -> None:
        client = PolperroClient(host="192.168.1.100")
        client._key = "fakekey123456789"
        client._protocol = object()  # type: ignore[assignment]

        with pytest.raises(ValueError, match="30-80"):
            import asyncio

            asyncio.get_event_loop().run_until_complete(client.set_target_humidity(25))

        with pytest.raises(ValueError, match="30-80"):
            import asyncio

            asyncio.get_event_loop().run_until_complete(client.set_target_humidity(85))

    def test_set_target_humidity_not_multiple_of_5(self) -> None:
        client = PolperroClient(host="192.168.1.100")
        client._key = "fakekey123456789"
        client._protocol = object()  # type: ignore[assignment]

        with pytest.raises(ValueError, match="multiple of 5"):
            import asyncio

            asyncio.get_event_loop().run_until_complete(client.set_target_humidity(33))
