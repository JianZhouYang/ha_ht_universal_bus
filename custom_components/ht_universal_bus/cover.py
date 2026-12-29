"""继电器类."""

from __future__ import annotations

from typing import Any

from homeassistant.components.cover import (
    ATTR_POSITION,
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, HTBUS_DEVICES_KEY, HTBUS_NOTYFIY_MANAGE_KEY
from .ht_device import HTBusCover, HTBusDevice
from .notify import NotifyManager


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """relay实体类添加."""

    cover_devices = []
    htbus_devices: list[HTBusDevice] = hass.data[DOMAIN][HTBUS_DEVICES_KEY][
        entry.entry_id
    ]
    for htbus_device_info in htbus_devices:
        if isinstance(htbus_device_info, HTBusCover):
            cover = HTBusCoverEntity(entry.entry_id, htbus_device_info)
            cover_devices.append(cover)

    if len(cover_devices) > 0:
        async_add_entities(cover_devices)


class HTBusCoverEntity(CoverEntity):
    """继电器实体类."""

    def __init__(
        self,
        config_entry_id: str,
        device: HTBusCover,
    ) -> None:
        """."""
        self.__config_entry_id = config_entry_id
        self.__device = device
        self._attr_unique_id = device.uuid
        self._attr_name = f"[{device.addr}]_{device.modeName}"
        self._attr_should_poll = False
        self._attr_supported_features = (
            CoverEntityFeature.OPEN
            | CoverEntityFeature.CLOSE
            | CoverEntityFeature.STOP
            | CoverEntityFeature.SET_POSITION
        )
        self._attr_device_class = CoverDeviceClass.CURTAIN

    @property
    def device_info(self) -> DeviceInfo:
        """返回信息."""
        return {
            "identifiers": {
                (DOMAIN, self.__device.uuid)
            },  # 必须与注册设备时的设备信息中的identifiers一致,才能与对应设备绑定
            "name": f"[{self.__device.addr}]_{self.__device.modeName}_{self.__device.uuid}",
            "model": self.__device.modeName,
            "manufacturer": self.__device.manufacturer,
            "serial_number": self.__device.uuid,
            "sw_version": self.__device.version,
        }

    async def async_added_to_hass(self) -> None:
        """."""
        notify_manage: NotifyManager = self.hass.data[DOMAIN][HTBUS_NOTYFIY_MANAGE_KEY]
        notify_manage.add_cover_callback(
            self.__config_entry_id,
            self.__device.addr,
            self.on_cover_changed,
            self.__device.uuid,
        )

    async def async_will_remove_from_hass(self) -> None:
        """."""
        notify_manage: NotifyManager = self.hass.data[DOMAIN][HTBUS_NOTYFIY_MANAGE_KEY]
        notify_manage.remove_cover_callback(
            self.__config_entry_id,
            self.__device.addr,
            self.__device.uuid,
        )

    @property
    def is_closed(self) -> bool | None:
        """必需属性：窗帘是否完全关闭.返回 None 表示状态未知."""
        position = self.__device.get_position()
        if position is None:
            return None
        return position == 0

    @property
    def current_cover_position(self) -> int | None:
        """当前位置：0 为全关,100 为全开."""
        return self.__device.get_position()

    async def async_open_cover(self, **kwargs: Any) -> None:
        """Open the blind."""
        # print(f"async_open_cover--->{kwargs}")
        self.__device.set_cover_position(100, 0)
        self.async_write_ha_state()

    async def async_close_cover(self, **kwargs: Any) -> None:
        """Close the blind."""
        # print(f"async_close_cover--->{kwargs}")
        self.__device.set_cover_position(0, 1)
        self.async_write_ha_state()

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        """Move the blind to a position."""
        # print(f"async_set_cover_position--->{kwargs}")

        is_send = False
        cmd_index = 0
        pos = kwargs[ATTR_POSITION]
        if pos == 0:
            cmd_index = 1
            is_send = True
        elif pos == 25:
            cmd_index = 4
            is_send = True
        elif pos == 75:
            cmd_index = 5
            is_send = True
        elif pos == 100:
            cmd_index = 6
            is_send = True

        self.__device.set_cover_position(kwargs[ATTR_POSITION], cmd_index, is_send)
        self.async_write_ha_state()

    async def async_stop_cover(self, **kwargs: Any) -> None:
        """Stop the blind."""
        # print(f"async_stop_cover--->{kwargs}")
        self.__device.set_cover_stop(2)
        self.async_write_ha_state()

    def on_cover_changed(self, cmd_index: int):
        """."""
        # print(f"on_cover_changed---->{cmd_index}")
        # 0:打开;1:关闭;2:停止;3:打开0%;4:打开25%;5:打开75%;6:打开100%;
        if cmd_index == 0:
            self.__device.set_cover_position(100, cmd_index, False)
        elif cmd_index == 1:
            self.__device.set_cover_position(0, cmd_index, False)
        elif cmd_index == 2:
            self.__device.set_cover_stop(cmd_index, False)
        elif cmd_index == 3:
            self.__device.set_cover_position(0, cmd_index, False)
        elif cmd_index == 4:
            self.__device.set_cover_position(25, cmd_index, False)
        elif cmd_index == 5:
            self.__device.set_cover_position(75, cmd_index, False)
        elif cmd_index == 6:
            self.__device.set_cover_position(100, cmd_index, False)

        self.async_write_ha_state()
