import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in Home Assistant test fixtures."""
    yield


@pytest.fixture
def expected_lingering_timers() -> bool:
    """Allow background Home Assistant Store/Debouncer timers during teardown."""
    return True


@pytest.fixture(autouse=True)
def mock_bluetooth_adapters(request: pytest.FixtureRequest) -> None:
    """Mark bluetooth_adapters and usb as loaded when the hass fixture is used."""
    if "hass" in request.fixturenames:
        hass = request.getfixturevalue("hass")
        hass.config.components.add("usb")
        hass.config.components.add("bluetooth_adapters")
