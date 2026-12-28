from unittest.mock import AsyncMock, patch

import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in Home Assistant test fixtures."""
    yield


@pytest.fixture(autouse=True)
def mock_bluetooth_adapters():
    """Mock bluetooth_adapters and usb setup on headless CI runners without D-Bus."""
    with (
        patch(
            "homeassistant.components.usb.async_setup",
            new=AsyncMock(return_value=True),
        ),
        patch(
            "homeassistant.components.bluetooth_adapters.async_setup",
            new=AsyncMock(return_value=True),
        ),
    ):
        yield
