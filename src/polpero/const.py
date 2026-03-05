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

# Humidity encoding: Dwet = (humidity% / 5) - 3, humidity% = (Dwet + 3) * 5
HUMIDITY_MIN = 30
HUMIDITY_MAX = 80
HUMIDITY_STEP = 5

# Temperature sensor offset (raw value - 40 = Celsius)
TEMP_OFFSET = 40


class Mode(IntEnum):
    """Dehumidifier operating mode (Dmod values)."""

    DEHUMIDIFY = 2
    LAUNDRY = 5
    PURIFY = 9


class FanSpeed(IntEnum):
    """Fan speed setting (WdSpd values)."""

    AUTO = 0
    LOW = 1
    MEDIUM = 3
    HIGH = 5


class AirQuality(IntEnum):
    """Air quality level from PM2.5 sensor."""

    EXCELLENT = 1
    GOOD = 2
    BAD = 3


# Gree protocol property names — official 13805 cloud columns
PROP_POWER = "Pow"
PROP_MODE = "Dmod"
PROP_TARGET_HUMIDITY = "Dwet"
PROP_FAN_SPEED = "WdSpd"
PROP_WATER_FULL = "DwatFul"
PROP_LIGHT = "Lig"
PROP_SWING = "SwUpDn"
PROP_UVC = "Health"
PROP_QUIET = "Quiet"
PROP_PM25 = "PM2P5"
PROP_AIR_QUALITY = "airQlt"
PROP_CURRENT_HUMIDITY = "DwatSen"
PROP_CHILD_LOCK = "ChildLock"
PROP_TIMER = "AppTimer"
PROP_ERROR = "AllErr"
PROP_MODEL_TYPE = "ModelType"
PROP_FILTER = "Dfltr"

# Extra properties (not in official cloud columns but useful)
PROP_IONISER = "Air"
PROP_TURBO = "Tur"
PROP_TEMPERATURE = "TemSen"
PROP_TEMP_UNIT = "TemUn"

# Official model 13805 status columns (from Ewpe Smart APK short_json_config.xml)
STATUS_COLUMNS = [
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
    PROP_MODEL_TYPE,
    PROP_FILTER,
]

# Extended columns including AC-inherited extras
STATUS_COLUMNS_EXTENDED = STATUS_COLUMNS + [
    PROP_IONISER,
    PROP_TURBO,
    PROP_TEMPERATURE,
    PROP_TEMP_UNIT,
]


def dwet_to_humidity(dwet: int) -> int:
    """Convert a Dwet protocol value to a humidity percentage."""
    return (dwet + 3) * HUMIDITY_STEP


def humidity_to_dwet(humidity: int) -> int:
    """Convert a humidity percentage to a Dwet protocol value."""
    return humidity // HUMIDITY_STEP - 3
