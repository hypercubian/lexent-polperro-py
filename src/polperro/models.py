"""Data models for device information and state."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from polperro.const import (
    PROP_AIR_QUALITY,
    PROP_CHILD_LOCK,
    PROP_CURRENT_HUMIDITY,
    PROP_ERROR,
    PROP_FAN_SPEED,
    PROP_FILTER,
    PROP_IONISER,
    PROP_LIGHT,
    PROP_MODE,
    PROP_PM25,
    PROP_POWER,
    PROP_QUIET,
    PROP_SWING,
    PROP_TARGET_HUMIDITY,
    PROP_TEMP_UNIT,
    PROP_TEMPERATURE,
    PROP_TIMER,
    PROP_TURBO,
    PROP_UVC,
    PROP_WATER_FULL,
    TEMP_OFFSET,
    AirQuality,
    FanSpeed,
    Mode,
    dwet_to_humidity,
)


@dataclass(frozen=True)
class DeviceInfo:
    """Information about a discovered device."""

    mac: str
    name: str
    ip: str
    port: int
    brand: str
    model: str
    version: str

    @classmethod
    def from_scan_response(cls, data: dict[str, Any], ip: str, port: int) -> DeviceInfo:
        """Create a DeviceInfo from a Gree scan response payload."""
        return cls(
            mac=data.get("mac", ""),
            name=data.get("name", ""),
            ip=ip,
            port=port,
            brand=data.get("brand", ""),
            model=data.get("mid", ""),
            version=data.get("ver", ""),
        )


@dataclass(frozen=True)
class DeviceState:
    """Current state of a Polperro dehumidifier."""

    power: bool
    mode: Mode
    target_humidity: int
    fan_speed: FanSpeed
    water_full: bool
    light: bool
    swing: bool
    uvc_enabled: bool
    quiet: bool
    pm25: AirQuality
    air_quality: AirQuality
    current_humidity: int
    child_lock: bool
    timer: int
    error_code: int
    filter_status: int
    ioniser_enabled: bool
    turbo: bool
    temperature: int
    temp_unit_fahrenheit: bool

    @classmethod
    def from_status_response(cls, cols: list[str], dat: list[int]) -> DeviceState:
        """Create a DeviceState from a Gree status response.

        Args:
            cols: List of property names from the response.
            dat: List of corresponding property values.
        """
        props = dict(zip(cols, dat))
        return cls(
            power=bool(props.get(PROP_POWER, 0)),
            mode=Mode(props.get(PROP_MODE, Mode.DEHUMIDIFY)),
            target_humidity=dwet_to_humidity(props.get(PROP_TARGET_HUMIDITY, 7)),
            fan_speed=FanSpeed(props.get(PROP_FAN_SPEED, 0)),
            water_full=bool(props.get(PROP_WATER_FULL, 0)),
            light=bool(props.get(PROP_LIGHT, 0)),
            swing=bool(props.get(PROP_SWING, 0)),
            uvc_enabled=bool(props.get(PROP_UVC, 0)),
            quiet=props.get(PROP_QUIET, 0) == 2,
            pm25=AirQuality(props.get(PROP_PM25, 1)),
            air_quality=AirQuality(props.get(PROP_AIR_QUALITY, 1)),
            current_humidity=props.get(PROP_CURRENT_HUMIDITY, 0),
            child_lock=bool(props.get(PROP_CHILD_LOCK, 0)),
            timer=props.get(PROP_TIMER, 0),
            error_code=props.get(PROP_ERROR, 0),
            filter_status=props.get(PROP_FILTER, 0),
            ioniser_enabled=bool(props.get(PROP_IONISER, 0)),
            turbo=bool(props.get(PROP_TURBO, 0)),
            temperature=props.get(PROP_TEMPERATURE, TEMP_OFFSET) - TEMP_OFFSET,
            temp_unit_fahrenheit=bool(props.get(PROP_TEMP_UNIT, 0)),
        )
