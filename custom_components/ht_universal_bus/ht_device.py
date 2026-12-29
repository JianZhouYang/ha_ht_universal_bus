"""数据对象类."""

import json
from typing import override

from .ht_protocol import HTProtocol


class HTUniversalDeviceType:
    """设备类型定义."""

    DEVIE_TYPE_PANEL = 0x01
    DEVIE_TYPE_RELAY = 0x02
    DEVIE_TYPE_FAN = 0x03
    DEVIE_TYPE_SWITCH_PANEL = 0x04
    DEVIE_TYPE_COVER = 0x05

    @staticmethod
    def get_type_name(type: int) -> str:
        """获取设备类型名称."""
        ty_name = "未知类型"
        match type:
            case 0x01:
                ty_name = "按键面板"
            case 0x02:
                ty_name = "继电器"
            case 0x03:
                ty_name = "风扇"
            case 0x04:
                ty_name = "开关面板"
            case 0x05:
                ty_name = "窗帘"
        return ty_name


class HTBusRelayAttribute:
    """继电器属性."""

    def __init__(
        self,
        send_cmd: list[list[str]] | None = None,
        monitor_cmd: list[list[str]] | None = None,
    ) -> None:
        """."""
        if send_cmd is None:
            send_cmd = []
        if monitor_cmd is None:
            monitor_cmd = []
        self.send_cmd = [list(cmds) for cmds in send_cmd]
        self.monitor_cmd = [list(cmds) for cmds in monitor_cmd]


class HTBusCurtainAttribute:
    """窗帘命令属性."""

    def __init__(
        self,
        send_cmd: list[str] | None = None,
        monitor_cmd: list[str] | None = None,
    ) -> None:
        """."""
        self.send_cmd = list(send_cmd) if send_cmd is not None else []
        self.monitor_cmd = list(monitor_cmd) if monitor_cmd is not None else []


class HTBusDevice:
    """设备基类."""

    def __init__(
        self,
        uuid: str,
        addr: int,
        model: int,
        type: int,
        version: str,
        gidStr: str = "",
        protoVersion: int = 0,
        remark: str = "",
        manufacturer="Bellavim",
        panel_key_cmd: list[str] | None = None,
        relay_attribute: HTBusRelayAttribute | None = None,
        netid: int = 0,
    ) -> None:
        """."""
        if panel_key_cmd is None:
            panel_key_cmd = []
        self.__uuid = uuid
        self.__addr = addr
        self.__model = model
        self.__type = type
        self.__version = version
        self.__gidStr = gidStr
        self.__protoVersion = protoVersion
        self.__remark = remark
        self.__manufacturer = manufacturer
        self.__panel_key_cmd = list(panel_key_cmd)
        self.__relay_attribute = relay_attribute
        self.__entity_id = ""
        self.__callback = None
        self._bus_id = netid

    @property
    def uuid(self) -> str:
        """."""
        return self.__uuid

    @property
    def addr(self) -> int:
        """."""
        return self.__addr

    @property
    def model(self) -> int:
        """."""
        return self.__model

    @property
    def type(self) -> int:
        """."""
        return self.__type

    @property
    def version(self) -> str:
        """."""
        return self.__version

    @property
    def gidStr(self) -> str:
        """."""
        return self.__gidStr

    @property
    def protoVersion(self) -> int:
        """."""
        return self.__protoVersion

    @property
    def modeName(self) -> str:
        """."""
        return HTUniversalDeviceType.get_type_name(self.__model)

    @property
    def bus_id(self) -> int:
        """."""
        return self._bus_id

    @property
    def remark(self) -> str:
        """."""
        return self.__remark

    @remark.setter
    def remark(self, value):
        self._remark = value

    @property
    def manufacturer(self) -> str:
        """."""
        return self.__manufacturer

    @property
    def panel_key_count(self) -> int:
        """."""
        return len(self.__panel_key_cmd)

    @property
    def panel_key_cmd(self) -> list[str]:
        """."""
        return self.__panel_key_cmd

    @property
    def relay_attribute(self) -> HTBusRelayAttribute | None:
        """."""
        return self.__relay_attribute

    def release(self):
        """."""
        self.__callback = None

    def set_callback(self, bus_id: int, entity_id: str, callback):
        """设置发送数据callback."""
        if self._bus_id == 0:
            self._bus_id = bus_id
        self.__entity_id = entity_id
        self.__callback = callback

    def has_relay(self) -> bool:
        """是否有继电器."""
        return False

    def get_channel_count(self) -> int:
        """获取继电器通道数量."""
        return 0

    def is_included_in_monitors(self, cmd: str) -> bool:
        """是否包含在监听指令集合里."""
        return False

    def _protected_send_data(self, buf: bytearray):
        # print(f"buf--->{buf.hex()}")
        if self.__callback is not None:
            self.__callback(self.__entity_id, buf)


class LightDevice(HTBusDevice):
    """灯."""

    # 时间间隔,30代表3秒
    __interval: int = 30
    __brightness: int = 255
    __temperature: int = 0

    def __dimming(self, id: int, speed: int, brightness: int, colorTemperature: int):
        # print(
        #     f"set light ID {id}  brightness--->{brightness}  colorTemperature--->{colorTemperature}"
        # )
        cmd_byte_array = HTProtocol.get_dimming_data(
            id, speed, brightness, colorTemperature, self._bus_id
        )
        if cmd_byte_array is None:
            return False
        super()._protected_send_data(cmd_byte_array)
        return True

    def turn_on(
        self,
        brightness: int | None,
        color_temp_kelvin: int | None,
    ):
        """调节灯光亮度及色温 brightness:0-255; color_temp_kelvin:6535-2000;."""
        if brightness is not None:
            self.__brightness = brightness
        if color_temp_kelvin is not None:
            self.__temperature = color_temp_kelvin

        return self.__dimming(
            self.addr, self.__interval, self.__brightness, self.__temperature
        )

    def turn_off(self):
        """关闭灯."""
        self.__brightness = 0
        return self.__dimming(
            self.addr, self.__interval, self.__brightness, self.__temperature
        )

    def on_changed(self, brightness: int, temperature: int):
        """同步亮度及色温."""
        self.__brightness = brightness
        self.__temperature = temperature

    def switch_255_to_6500(self, value: int):
        """."""
        return int(0.5 + 2700 + 3800 / 255.0 * value)


class LightGroupDevice(HTBusDevice):
    """灯组."""

    # 时间间隔,30代表3秒
    __interval: int = 30
    __brightness: int = 255
    __temperature: int = 0

    def __dimming(self, id: int, speed: int, brightness: int, colorTemperature: int):
        # print(
        #     f"set light group ID {id}  brightness--->{brightness}  colorTemperature--->{colorTemperature}"
        # )
        cmd_byte_array = HTProtocol.get_group_dimming_data(
            id, speed, brightness, colorTemperature, self._bus_id
        )
        if cmd_byte_array is None:
            return False
        super()._protected_send_data(cmd_byte_array)
        return True

    def turn_on(
        self,
        brightness: int | None,
        color_temp_kelvin: int | None,
    ):
        """调节灯光亮度及色温 brightness:0-255; color_temp_kelvin:6500-2700;."""
        if brightness is not None:
            self.__brightness = brightness
        if color_temp_kelvin is not None:
            self.__temperature = color_temp_kelvin

        return self.__dimming(
            self.addr, self.__interval, self.__brightness, self.__temperature
        )

    def turn_off(self):
        """关闭灯."""
        self.__brightness = 0
        return self.__dimming(
            self.addr, self.__interval, self.__brightness, self.__temperature
        )

    def on_changed(self, brightness: int, temperature: int):
        """同步亮度及色温."""
        self.__brightness = brightness
        self.__temperature = temperature

    def switch_255_to_6500(self, value: int):
        """."""
        return int(0.5 + 2700 + 3800 / 255.0 * value)


class HTBusRelay(HTBusDevice):
    """继电器."""

    def __set_status(self, addr: int, index: int, state: bool):
        relay_attribute = self.relay_attribute
        if relay_attribute is None or index >= len(relay_attribute.send_cmd):
            return
        cmds = relay_attribute.send_cmd[index]
        cmd_index = 1 if state else 0
        if cmd_index >= len(cmds) or cmds[cmd_index] == "":
            return
        cmd_byte_array = bytearray.fromhex(cmds[cmd_index])
        super()._protected_send_data(cmd_byte_array)

    @override
    def has_relay(self) -> bool:
        """是否有继电器."""
        return True

    @override
    def get_channel_count(self) -> int:
        """获取继电器通道数."""
        relay_attribute = self.relay_attribute
        if relay_attribute is None:
            return 0
        return max(
            len(relay_attribute.send_cmd),
            len(relay_attribute.monitor_cmd),
        )

    def get_monitor_cmd_index(self, cmd: str) -> tuple[int, int] | None:
        """获取匹配的监听命令通道及状态索引."""
        relay_attribute = self.relay_attribute
        if relay_attribute is None:
            return None
        for channel, cmds in enumerate(relay_attribute.monitor_cmd):
            for status, cmd_group in enumerate(cmds):
                if any(part.strip().upper() == cmd for part in cmd_group.split(",")):
                    return channel, status
        return None

    @override
    def is_included_in_monitors(self, cmd: str) -> bool:
        """是否包含在监听指令集合里."""
        return self.get_monitor_cmd_index(cmd) is not None

    def set_channel_status(self, index: int, state: bool):
        """设置继电器通道状态."""
        self.__set_status(self.addr, index, state)


class HTBusHWSceneTrigger(HTBusDevice):
    """华为场景触发器."""


class HTBusPanel(HTBusRelay):
    """触发面板."""

    def get_key_count(self) -> int:
        """获取面板按键数量."""
        return self.panel_key_count

    def get_key_index(self, cmd: str) -> int | None:
        """获取包含指定命令的按键索引."""
        for index, key_cmd in enumerate(self.panel_key_cmd):
            if any(part.strip().upper() == cmd for part in key_cmd.split(",")):
                return index
        return None

    @override
    def is_included_in_monitors(self, cmd: str) -> bool:
        """是否包含在监听指令集合里."""
        return self.get_key_index(cmd) is not None


class HTBusSwitchPanel(HTBusRelay):
    """开关面板."""


class HTBusCover(HTBusDevice):
    """窗帘."""

    position: int = 0

    def __init__(
        self,
        uuid: str,
        addr: int,
        model: int,
        type: int,
        version: str,
        curtain_attribute: HTBusCurtainAttribute | None = None,
        netid: int = 0,
    ) -> None:
        """."""
        super().__init__(uuid, addr, model, type, version, netid=netid)
        self.__curtain_attribute = curtain_attribute

    @property
    def curtain_attribute(self) -> HTBusCurtainAttribute | None:
        """."""
        return self.__curtain_attribute

    def __send_cmd(self, cmd_index: int) -> None:
        """发送指定索引的窗帘命令."""
        curtain_attribute = self.curtain_attribute
        if (
            curtain_attribute is None
            or cmd_index < 0
            or cmd_index >= len(curtain_attribute.send_cmd)
        ):
            return

        for cmd in curtain_attribute.send_cmd[cmd_index].split(","):
            cmd = cmd.strip()
            if not cmd:
                continue
            super()._protected_send_data(bytearray.fromhex(cmd))

    def __set_position(self, addr: int, pos: int, cmd_index: int, is_send: bool = True):
        """."""
        self.position = pos
        if is_send:
            self.__send_cmd(cmd_index)

    def get_monitor_cmd_index(self, cmd: str) -> int | None:
        """获取匹配的监听命令索引."""
        curtain_attribute = self.curtain_attribute
        if curtain_attribute is None:
            return None
        for index, cmds in enumerate(curtain_attribute.monitor_cmd):
            if any(part.strip().upper() == cmd for part in cmds.split(",")):
                return index
        return None

    @override
    def is_included_in_monitors(self, cmd: str) -> bool:
        """是否包含在监听指令集合里."""
        return self.get_monitor_cmd_index(cmd) is not None

    def get_position(self) -> int:
        """."""
        return self.position

    def set_cover_position(
        self, pos: int, cmd_index: int, is_send: bool = True
    ) -> None:
        """设置窗帘位置."""
        self.__set_position(self.addr, pos, cmd_index, is_send)

    def set_cover_stop(self, cmd_index: int, is_send: bool = True) -> None:
        """设置窗帘位置."""
        if is_send:
            self.__send_cmd(cmd_index)


class ChintSensor(HTBusDevice):
    """正泰传感器."""

    def is_illuminance(self) -> bool:
        """是否有光照度."""
        if self.model in {0x0401, 0x0402}:
            return True
        return False

    def is_microwave(self) -> bool:
        """是否有微波."""
        if self.model == 0x0402:
            return True
        return False

    def is_Infrared(self) -> bool:
        """是否有红外."""
        if self.model == 0x0401:
            return True
        return False


def jsonstr_to_htbus_devices(jsonStr: str) -> list[HTBusDevice]:
    """json字串转成设备集合."""
    deviceList = []
    try:
        json_list = json.loads(jsonStr)
        devices = json_list if isinstance(json_list, list) else [json_list]
        for obj in devices:
            model = obj.get("model", 0)
            device_type = model
            version = obj.get("ver", "")
            netid = obj.get("netid", 0)
            match device_type:
                case HTUniversalDeviceType.DEVIE_TYPE_PANEL:
                    device = HTBusPanel(
                        obj["uuid"],
                        obj["addr"],
                        model,
                        device_type,
                        version,
                        panel_key_cmd=[
                            cmd.upper() for cmd in obj.get("panel_key_cmd") or []
                        ],
                        netid=netid,
                    )
                case HTUniversalDeviceType.DEVIE_TYPE_RELAY:
                    relay_channel = obj.get("relay_channel") or {}
                    device = HTBusRelay(
                        obj["uuid"],
                        obj["addr"],
                        model,
                        device_type,
                        version,
                        relay_attribute=HTBusRelayAttribute(
                            send_cmd=[
                                [cmd.upper() for cmd in cmds]
                                for cmds in relay_channel.get("send_cmd") or []
                            ],
                            monitor_cmd=[
                                [cmd.upper() for cmd in cmds]
                                for cmds in relay_channel.get("monitor_cmd") or []
                            ],
                        ),
                        netid=netid,
                    )
                case HTUniversalDeviceType.DEVIE_TYPE_FAN:
                    device = ChintSensor(
                        obj["uuid"],
                        obj["addr"],
                        model,
                        device_type,
                        version,
                        netid=netid,
                    )
                case HTUniversalDeviceType.DEVIE_TYPE_SWITCH_PANEL:
                    relay_channel = obj.get("relay_channel") or {}
                    device = HTBusSwitchPanel(
                        obj["uuid"],
                        obj["addr"],
                        model,
                        device_type,
                        version,
                        relay_attribute=HTBusRelayAttribute(
                            send_cmd=[
                                [cmd.upper() for cmd in cmds]
                                for cmds in relay_channel.get("send_cmd") or []
                            ],
                            monitor_cmd=[
                                [cmd.upper() for cmd in cmds]
                                for cmds in relay_channel.get("monitor_cmd") or []
                            ],
                        ),
                        netid=netid,
                    )
                case HTUniversalDeviceType.DEVIE_TYPE_COVER:
                    curtain_cmd = obj.get("curtain_cmd") or {}
                    device = HTBusCover(
                        obj["uuid"],
                        obj["addr"],
                        model,
                        device_type,
                        version,
                        curtain_attribute=HTBusCurtainAttribute(
                            send_cmd=[
                                cmd.upper() for cmd in curtain_cmd.get("send_cmd") or []
                            ],
                            monitor_cmd=[
                                cmd.upper()
                                for cmd in curtain_cmd.get("monitor_cmd") or []
                            ],
                        ),
                        netid=netid,
                    )
                case _:
                    device = HTBusDevice(
                        obj["uuid"],
                        obj["addr"],
                        model,
                        device_type,
                        version,
                        netid=netid,
                    )

            deviceList.append(device)
    except Exception as e:
        print(str(e))

    return deviceList


def htbus_devices_to_jsonstr(devices: list[HTBusDevice]) -> str:
    """将设备转成json字串."""
    data_lists = []
    for device in devices:
        data = {
            "uuid": device.uuid,
            "addr": device.addr,
            "model": device.model,
            "ver": device.version,
            "netid": device.bus_id,
        }
        if device.panel_key_cmd:
            data["panel_key_cmd"] = device.panel_key_cmd
        if isinstance(device, HTBusCover):
            curtain_attribute = device.curtain_attribute
            if curtain_attribute is not None and (
                curtain_attribute.send_cmd or curtain_attribute.monitor_cmd
            ):
                data["curtain_cmd"] = {
                    "send_cmd": curtain_attribute.send_cmd,
                    "monitor_cmd": curtain_attribute.monitor_cmd,
                }
        relay_attribute = device.relay_attribute
        if relay_attribute is not None and (
            relay_attribute.send_cmd or relay_attribute.monitor_cmd
        ):
            data["relay_channel"] = {
                "send_cmd": relay_attribute.send_cmd,
                "monitor_cmd": relay_attribute.monitor_cmd,
            }
        data_lists.append(data)

    json_str = ""
    try:
        json_str = json.dumps(data_lists)
    except Exception as e:
        print(str(e))

    # print(f"json_str--->{json_str}")
    return json_str
