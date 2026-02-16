"""Root conftest — shared fixtures for all test tiers."""

import pytest


def pytest_configure(config: pytest.Config) -> None:
    """Register custom markers."""
    config.addinivalue_line("markers", "slow: marks tests as slow running")
    config.addinivalue_line(
        "markers", "integration: marks tests requiring a real device"
    )
    config.addinivalue_line("markers", "functional: functional tests")
    config.addinivalue_line("markers", "bdd: BDD tests")
