import pytest
from homeassistant.core import HomeAssistant


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in Home Assistant test fixtures."""
    yield


@pytest.fixture(autouse=True)
def mock_bluetooth_adapters(hass: HomeAssistant) -> None:
    """Mark bluetooth_adapters and usb as loaded on headless CI runners."""
    hass.config.components.add("usb")
    hass.config.components.add("bluetooth_adapters")
    
