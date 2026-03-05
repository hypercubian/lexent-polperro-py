"""Tests for data models."""

import pytest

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
    AirQuality,
    FanSpeed,
    Mode,
    dwet_to_humidity,
    humidity_to_dwet,
)
from polperro.models import DeviceInfo, DeviceState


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
    def test_from_status_response_full(self) -> None:
        """Test with all official + extra columns matching real device."""
        cols = [
            PROP_POWER,
            PROP_MODE,
            PROP_TARGET_HUMIDITY,
            PROP_FAN_SPEED,
            PROP_WATER_FULL,
            PROP_LIGHT,
            PROP_SWING,
            PROP_UVC,
            PROP_QUIET,
            PROP_PM25,
            PROP_AIR_QUALITY,
            PROP_CURRENT_HUMIDITY,
            PROP_CHILD_LOCK,
            PROP_TIMER,
            PROP_ERROR,
            PROP_FILTER,
            PROP_IONISER,
            PROP_TURBO,
            PROP_TEMPERATURE,
            PROP_TEMP_UNIT,
        ]
        # Realistic values from real device:
        # Dmod=5 (Laundry), Dwet=7 (50%), WdSpd=5 (High), Quiet=2 (on),
        # PM2P5=1, airQlt=1, DwatSen=39, TemSen=62 (22C), TemUn=0 (Celsius)
        dat = [1, 5, 7, 5, 0, 1, 1, 1, 2, 1, 1, 39, 0, 0, 0, 1, 0, 0, 62, 0]

        state = DeviceState.from_status_response(cols, dat)
        assert state.power is True
        assert state.mode == Mode.LAUNDRY
        assert state.target_humidity == 50
        assert state.fan_speed == FanSpeed.HIGH
        assert state.water_full is False
        assert state.light is True
        assert state.swing is True
        assert state.uvc_enabled is True
        assert state.quiet is True
        assert state.pm25 == AirQuality.EXCELLENT
        assert state.air_quality == AirQuality.EXCELLENT
        assert state.current_humidity == 39
        assert state.child_lock is False
        assert state.timer == 0
        assert state.error_code == 0
        assert state.filter_status == 1
        assert state.ioniser_enabled is False
        assert state.turbo is False
        assert state.temperature == 22
        assert state.temp_unit_fahrenheit is False

    def test_dwet_encoding_all_steps(self) -> None:
        """Verify Dwet 3-13 maps to 30-80% in 5% steps."""
        expected = {
            3: 30,
            4: 35,
            5: 40,
            6: 45,
            7: 50,
            8: 55,
            9: 60,
            10: 65,
            11: 70,
            12: 75,
            13: 80,
        }
        for dwet, humidity in expected.items():
            cols = [PROP_TARGET_HUMIDITY]
            dat = [dwet]
            state = DeviceState.from_status_response(cols, dat)
            assert state.target_humidity == humidity

    def test_quiet_off_when_zero(self) -> None:
        cols = [PROP_QUIET]
        dat = [0]
        state = DeviceState.from_status_response(cols, dat)
        assert state.quiet is False

    def test_quiet_on_when_two(self) -> None:
        cols = [PROP_QUIET]
        dat = [2]
        state = DeviceState.from_status_response(cols, dat)
        assert state.quiet is True

    def test_temperature_offset(self) -> None:
        cols = [PROP_TEMPERATURE]
        dat = [63]
        state = DeviceState.from_status_response(cols, dat)
        assert state.temperature == 23

    def test_defaults_when_cols_missing(self) -> None:
        state = DeviceState.from_status_response([], [])
        assert state.power is False
        assert state.mode == Mode.DEHUMIDIFY
        assert state.target_humidity == 50
        assert state.fan_speed == FanSpeed.AUTO
        assert state.temperature == 0


class TestDwetConversion:
    def test_dwet_to_humidity(self) -> None:
        assert dwet_to_humidity(3) == 30
        assert dwet_to_humidity(7) == 50
        assert dwet_to_humidity(13) == 80

    def test_humidity_to_dwet(self) -> None:
        assert humidity_to_dwet(30) == 3
        assert humidity_to_dwet(50) == 7
        assert humidity_to_dwet(80) == 13

    def test_roundtrip(self) -> None:
        for pct in range(30, 85, 5):
            assert dwet_to_humidity(humidity_to_dwet(pct)) == pct
