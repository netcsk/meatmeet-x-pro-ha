from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.meatmeet_xpro.const import DOMAIN

pytestmark = pytest.mark.usefixtures("enable_custom_integrations")


async def test_user_flow_valid_mac(hass: HomeAssistant) -> None:
    """Test manual setup normalizes a valid MAC address and creates an entry."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    with (
        patch("custom_components.meatmeet_xpro.async_setup_entry", return_value=True),
        patch("custom_components.meatmeet_xpro.async_unload_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_ADDRESS: "aa-bb-cc-dd-ee-ff"},
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "MeatMeet X Pro"
    assert result["data"] == {CONF_ADDRESS: "AA:BB:CC:DD:EE:FF"}


async def test_user_flow_invalid_mac(hass: HomeAssistant) -> None:
    """Test manual setup shows invalid_mac when the address is malformed."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_ADDRESS: "not-a-mac"},
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_ADDRESS: "invalid_mac"}


async def test_bluetooth_discovery_flow(hass: HomeAssistant) -> None:
    """Test Bluetooth auto-discovery confirmation creates an uppercase entry."""
    discovery = SimpleNamespace(
        name="ME_BOXS01",
        address="aa:bb:cc:dd:ee:ff",
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_BLUETOOTH},
        data=discovery,
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "bluetooth_confirm"

    with (
        patch("custom_components.meatmeet_xpro.async_setup_entry", return_value=True),
        patch("custom_components.meatmeet_xpro.async_unload_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "ME_BOXS01"
    assert result["data"] == {CONF_ADDRESS: "AA:BB:CC:DD:EE:FF"}
