"""Protocol constants and enums for the Lexent Polperro dehumidifier."""

from enum import IntEnum

# Gree protocol defaults
GENERIC_KEY = "a3K8Bx%2r8Y7#xDh"
DEFAULT_PORT = 7000
BROADCAST_ADDRESS = "255.255.255.255"

# Timeout defaults (seconds)
DISCOVERY_TIMEOUT = 3.0
BIND_TIMEOUT = 5.0
COMMAND_TIMEOUT = 5.0


class Mode(IntEnum):
    """Dehumidifier operating mode."""

    AUTO = 1
    CONTINUOUS = 2
    QUIET = 3
    LAUNDRY = 4


class FanSpeed(IntEnum):
    """Fan speed setting."""

    AUTO = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class AirQualityLevel(IntEnum):
    """PM2.5 air quality classification (µg/m³ thresholds)."""

    EXCELLENT = 1  # 0-12
    GOOD = 2  # 13-35
    MODERATE = 3  # 36-55
    POOR = 4  # 56-150
    VERY_POOR = 5  # 151+


def classify_air_quality(pm25: int) -> AirQualityLevel:
    """Classify a PM2.5 reading into an air quality level."""
    if pm25 <= 12:
        return AirQualityLevel.EXCELLENT
    if pm25 <= 35:
        return AirQualityLevel.GOOD
    if pm25 <= 55:
        return AirQualityLevel.MODERATE
    if pm25 <= 150:
        return AirQualityLevel.POOR
    return AirQualityLevel.VERY_POOR


# Gree protocol property names used by the Polperro
PROP_POWER = "Pow"
PROP_MODE = "Mod"
PROP_TARGET_HUMIDITY = "Dwet"
PROP_FAN_SPEED = "WdSpd"
PROP_IONISER = "Air"
PROP_UVC = "Health"
PROP_CHILD_LOCK = "SwhSlp"
PROP_LIGHT = "Lig"
PROP_TURBO = "Tur"
PROP_QUIET = "Quiet"
PROP_WATER_FULL = "WatFul"
PROP_FILTER_ALERT = "FilSig"
PROP_CURRENT_HUMIDITY = "DwatSen"
PROP_PM25 = "PM25"
PROP_TEMPERATURE = "TemSen"

# All status columns to request from the device
STATUS_COLUMNS = [
    PROP_POWER,
    PROP_MODE,
    PROP_TARGET_HUMIDITY,
    PROP_FAN_SPEED,
    PROP_IONISER,
    PROP_UVC,
    PROP_CHILD_LOCK,
    PROP_LIGHT,
    PROP_TURBO,
    PROP_QUIET,
    PROP_WATER_FULL,
    PROP_FILTER_ALERT,
    PROP_CURRENT_HUMIDITY,
    PROP_PM25,
    PROP_TEMPERATURE,
]
