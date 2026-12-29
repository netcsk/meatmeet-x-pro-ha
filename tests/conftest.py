import datetime

import pytest
from homeassistant.util import dt as dt_util


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in Home Assistant test fixtures."""
    yield


@pytest.fixture
def expected_lingering_timers() -> bool:
    """Allow background Home Assistant Store/Debouncer timers during teardown."""
    return True


@pytest.fixture(autouse=True)
def mock_bluetooth_adapters(request: pytest.FixtureRequest):
    """Mark bluetooth_adapters and usb as loaded and reset timezone on teardown."""
    if "hass" in request.fixturenames:
        hass = request.getfixturevalue("hass")
        hass.config.components.add("usb")
        hass.config.components.add("bluetooth_adapters")
    yield
    dt_util.set_default_time_zone(datetime.UTC)
