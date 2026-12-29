"""Services for the ht_universal_bus integration."""

from collections.abc import Awaitable, Callable
import inspect
import logging

import probatio

from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers.selector import ConfigEntrySelector

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

SERVICE_SEND_CMD = "send_cmd"

SERVICE_SEND_CMD_SCHEMA = probatio.Schema(
    {
        probatio.Required("config_entry_id"): ConfigEntrySelector(
            {"integration": DOMAIN}
        ),
        probatio.Required("cmd"): str,
    }
)

SendCmdCallback = Callable[[str, str], Awaitable[None] | None]

_send_cmd_callbacks: dict[str, SendCmdCallback] = {}


def set_send_cmd_callback(callback: SendCmdCallback) -> None:
    """Set the callback that handles send_cmd requests."""
    _send_cmd_callbacks[SERVICE_SEND_CMD] = callback


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register services for the ht_universal_bus integration."""
    if hass.services.has_service(DOMAIN, SERVICE_SEND_CMD):
        return

    async def handle_send_cmd(call: ServiceCall) -> None:
        config_entry_id = call.data["config_entry_id"]
        cmd = call.data["cmd"]
        _LOGGER.info(
            "Received config_entry_id:%s cmd:%s",
            config_entry_id,
            cmd,
        )
        callback = _send_cmd_callbacks.get(SERVICE_SEND_CMD)
        if callback is None:
            _LOGGER.warning("No send_cmd callback registered")
            return
        result = callback(config_entry_id, cmd)
        if inspect.isawaitable(result):
            await result

    hass.services.async_register(
        DOMAIN, SERVICE_SEND_CMD, handle_send_cmd, schema=SERVICE_SEND_CMD_SCHEMA
    )
