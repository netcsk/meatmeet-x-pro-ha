import pytest


@pytest.fixture(autouse=True)
def verify_cleanup():
    """Skip plugin sync cleanup check that runs before pytest-asyncio 1.3 stops hass."""
    yield


@pytest.fixture(autouse=True)
def mock_bluetooth_adapters(request: pytest.FixtureRequest) -> None:
    """Mark bluetooth_adapters and usb as loaded when the hass fixture is used."""
    if "hass" in request.fixturenames:
        hass = request.getfixturevalue("hass")
        hass.config.components.add("usb")
        hass.config.components.add("bluetooth_adapters")
