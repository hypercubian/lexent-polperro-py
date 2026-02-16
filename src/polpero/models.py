"""Data models for device information and state."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from polpero.const import (
    AirQualityLevel,
    FanSpeed,
    Mode,
    PROP_CHILD_LOCK,
    PROP_CURRENT_HUMIDITY,
    PROP_FAN_SPEED,
    PROP_FILTER_ALERT,
    PROP_IONISER,
    PROP_LIGHT,
    PROP_MODE,
    PROP_PM25,
    PROP_POWER,
    PROP_QUIET,
    PROP_TARGET_HUMIDITY,
    PROP_TEMPERATURE,
    PROP_TURBO,
    PROP_UVC,
    PROP_WATER_FULL,
    classify_air_quality,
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
    def from_scan_response(
        cls, data: dict[str, Any], ip: str, port: int
    ) -> DeviceInfo:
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
    ioniser_enabled: bool
    uvc_enabled: bool
    child_lock: bool
    light: bool
    turbo: bool
    quiet: bool
    water_full: bool
    filter_alert: bool
    current_humidity: int
    pm25: int
    temperature: int

    @property
    def air_quality(self) -> AirQualityLevel:
        """Classify the current PM2.5 reading."""
        return classify_air_quality(self.pm25)

    @classmethod
    def from_status_response(
        cls, cols: list[str], dat: list[int]
    ) -> DeviceState:
        """Create a DeviceState from a Gree status response.

        Args:
            cols: List of property names from the response.
            dat: List of corresponding property values.
        """
        props = dict(zip(cols, dat))
        return cls(
            power=bool(props.get(PROP_POWER, 0)),
            mode=Mode(props.get(PROP_MODE, 1)),
            target_humidity=props.get(PROP_TARGET_HUMIDITY, 50),
            fan_speed=FanSpeed(props.get(PROP_FAN_SPEED, 0)),
            ioniser_enabled=bool(props.get(PROP_IONISER, 0)),
            uvc_enabled=bool(props.get(PROP_UVC, 0)),
            child_lock=bool(props.get(PROP_CHILD_LOCK, 0)),
            light=bool(props.get(PROP_LIGHT, 0)),
            turbo=bool(props.get(PROP_TURBO, 0)),
            quiet=bool(props.get(PROP_QUIET, 0)),
            water_full=bool(props.get(PROP_WATER_FULL, 0)),
            filter_alert=bool(props.get(PROP_FILTER_ALERT, 0)),
            current_humidity=props.get(PROP_CURRENT_HUMIDITY, 0),
            pm25=props.get(PROP_PM25, 0),
            temperature=props.get(PROP_TEMPERATURE, 0),
        )
