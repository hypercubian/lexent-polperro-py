"""Integration tests that require a real Polperro device on the network.

Run with: pytest tests/integration/ -m slow
"""

import pytest

pytestmark = [pytest.mark.slow, pytest.mark.integration]


@pytest.fixture
async def client():
    """Create a connected client to a real device.

    Set POLPERRO_HOST env var to the device IP.
    """
    import os

    from polperro.client import PolperroClient

    host = os.environ.get("POLPERRO_HOST")
    if not host:
        pytest.skip("POLPERRO_HOST not set — no real device available")

    client = PolperroClient(host=host)
    await client.connect()
    yield client
    await client.disconnect()


class TestRealDevice:
    async def test_get_state(self, client) -> None:
        state = await client.get_state()
        assert 0 <= state.current_humidity <= 100
        assert -10 <= state.temperature <= 50

    async def test_power_toggle(self, client) -> None:
        state = await client.get_state()
        original = state.power

        await client.set_power(not original)
        new_state = await client.get_state()
        assert new_state.power != original

        # Restore
        await client.set_power(original)
