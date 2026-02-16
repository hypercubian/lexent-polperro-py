"""Tests for data models."""

from polpero.const import (
    AirQualityLevel,
    FanSpeed,
    Mode,
    PROP_CURRENT_HUMIDITY,
    PROP_FAN_SPEED,
    PROP_FILTER_ALERT,
    PROP_IONISER,
    PROP_MODE,
    PROP_PM25,
    PROP_POWER,
    PROP_TARGET_HUMIDITY,
    PROP_TEMPERATURE,
    PROP_UVC,
    PROP_WATER_FULL,
    classify_air_quality,
)
from polpero.models import DeviceInfo, DeviceState


class TestDeviceInfo:
    def test_from_scan_response(self) -> None:
        data = {
            "mac": "aabbccddeeff",
            "name": "Polperro",
            "brand": "lexent",
            "mid": "polperro30",
            "ver": "V1.2.0",
        }
        info = DeviceInfo.from_scan_response(data, "192.168.1.50", 7000)
        assert info.mac == "aabbccddeeff"
        assert info.name == "Polperro"
        assert info.ip == "192.168.1.50"
        assert info.port == 7000
        assert info.brand == "lexent"
        assert info.model == "polperro30"
        assert info.version == "V1.2.0"

    def test_from_scan_response_missing_fields(self) -> None:
        info = DeviceInfo.from_scan_response({}, "10.0.0.1", 7000)
        assert info.mac == ""
        assert info.name == ""
        assert info.brand == ""


class TestDeviceState:
    def test_from_status_response(self) -> None:
        cols = [
            PROP_POWER,
            PROP_MODE,
            PROP_TARGET_HUMIDITY,
            PROP_FAN_SPEED,
            PROP_IONISER,
            PROP_UVC,
            PROP_CURRENT_HUMIDITY,
            PROP_PM25,
            PROP_TEMPERATURE,
            PROP_WATER_FULL,
            PROP_FILTER_ALERT,
        ]
        dat = [1, 4, 55, 3, 1, 0, 62, 8, 22, 0, 1]

        state = DeviceState.from_status_response(cols, dat)
        assert state.power is True
        assert state.mode == Mode.LAUNDRY
        assert state.target_humidity == 55
        assert state.fan_speed == FanSpeed.HIGH
        assert state.ioniser_enabled is True
        assert state.uvc_enabled is False
        assert state.current_humidity == 62
        assert state.pm25 == 8
        assert state.temperature == 22
        assert state.water_full is False
        assert state.filter_alert is True

    def test_air_quality_property(self) -> None:
        cols = [PROP_PM25]
        dat = [10]
        state = DeviceState.from_status_response(cols, dat)
        assert state.air_quality == AirQualityLevel.EXCELLENT

    def test_defaults_when_cols_missing(self) -> None:
        state = DeviceState.from_status_response([], [])
        assert state.power is False
        assert state.mode == Mode.AUTO
        assert state.target_humidity == 50
        assert state.fan_speed == FanSpeed.AUTO


class TestClassifyAirQuality:
    def test_excellent(self) -> None:
        assert classify_air_quality(0) == AirQualityLevel.EXCELLENT
        assert classify_air_quality(12) == AirQualityLevel.EXCELLENT

    def test_good(self) -> None:
        assert classify_air_quality(13) == AirQualityLevel.GOOD
        assert classify_air_quality(35) == AirQualityLevel.GOOD

    def test_moderate(self) -> None:
        assert classify_air_quality(36) == AirQualityLevel.MODERATE
        assert classify_air_quality(55) == AirQualityLevel.MODERATE

    def test_poor(self) -> None:
        assert classify_air_quality(56) == AirQualityLevel.POOR
        assert classify_air_quality(150) == AirQualityLevel.POOR

    def test_very_poor(self) -> None:
        assert classify_air_quality(151) == AirQualityLevel.VERY_POOR
        assert classify_air_quality(999) == AirQualityLevel.VERY_POOR
