"""BDD step definitions for device control scenarios."""

import pytest
from pytest_bdd import given, parsers, scenario, then, when

from polpero.client import PolperoClient
from polpero.const import Mode

pytestmark = [pytest.mark.functional, pytest.mark.bdd]


@scenario(
    "../features/device_control.feature",
    "Invalid humidity is rejected",
)
def test_invalid_humidity_rejected() -> None:
    pass


@given("a Polperro client", target_fixture="client")
def polpero_client() -> PolperoClient:
    return PolperoClient(host="192.168.1.100")


@when(
    parsers.parse("I set the target humidity to {value:d}"),
    target_fixture="command_error",
)
def set_humidity(client: PolperoClient, value: int) -> Exception | None:
    try:
        import asyncio

        asyncio.get_event_loop().run_until_complete(
            client.set_target_humidity(value)
        )
        return None
    except (ValueError, RuntimeError) as exc:
        return exc


@then("a ValueError is raised")
def check_value_error(command_error: Exception | None) -> None:
    assert isinstance(command_error, ValueError)
