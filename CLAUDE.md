# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

`polperro` is a Python async client library for the **Lexent Polperro 30L dehumidifier/air purifier** (Gree model ID 13805). It communicates over the local network using the **Gree WiFi protocol** — AES-128-ECB encrypted JSON payloads over UDP (port 7000).

Real device: MAC `502cc626e9a5`, IP `192.168.2.8:7000`, firmware V1.2.1.

## Commands

```bash
# Install dependencies
poetry install

# Run all unit tests
poetry run pytest tests/unit/ -x

# Run a single test file or class
poetry run pytest tests/unit/polperro/test_models.py -x
poetry run pytest tests/unit/polperro/test_client.py::TestPolperroClientValidation -x

# Run integration tests (requires real device on network)
POLPERRO_HOST=192.168.2.8 poetry run pytest tests/integration/ -m integration

# Linting & formatting
poetry run black src/ tests/
poetry run isort src/ tests/
poetry run flake8 src/
poetry run mypy src/
poetry run pylint src/ -rn -sn --errors-only --disable=E0603,C0415
poetry run bandit -c pyproject.toml -r src/

# Pre-commit hooks
poetry run pre-commit run --all-files
```

## Architecture

```
PolperroClient (client.py)        ← High-level async API: connect/bind, get_state, set_*
    ↓
protocol.py                      ← Gree UDP packet builders + GreeProtocol (asyncio.DatagramProtocol)
    ↓
crypto.py                        ← AES-128-ECB encrypt/decrypt (pycryptodome)
    ↓
const.py                         ← Protocol constants, PROP_* mappings, enums (Mode, FanSpeed)
```

**Connection lifecycle:** `discover_devices()` broadcasts a UDP scan → devices respond → `PolperroClient.connect()` sends a bind request encrypted with `GENERIC_KEY` → device returns a device-specific key → all subsequent status/command packets use that key.

**models.py** contains frozen dataclasses (`DeviceInfo`, `DeviceState`) that parse raw Gree protocol responses (cols/dat arrays) into typed Python objects.

**discovery.py** handles network broadcast scanning, returning `DeviceInfo` objects for each responding device.

## Key Protocol Details

- All packets are JSON-encoded UDP datagrams
- Bind requests use `GENERIC_KEY`; post-bind uses the device-specific key from `bindok`
- Device properties use short string codes: `PROP_*` constants in `const.py`
- `STATUS_COLUMNS` = official 17 cloud columns for model 13805 (from Ewpe Smart APK)
- `STATUS_COLUMNS_EXTENDED` = those 17 + `Air`, `Tur`, `TemSen` (used for queries)
- Operating mode uses `Dmod` (not `Mod` which is AC-inherited and has no effect)
- Target humidity is encoded: `Dwet = humidity% / 5 - 3`, range 30-80% in 5% steps
- Fan speed uses non-sequential values: 0=Auto, 1=Low, 3=Medium, 5=High
- Temperature sensor has -40 offset: `temp_celsius = TemSen - 40`
- Quiet mode uses 0=off, 2=on (not boolean)
- `asyncio_mode = "auto"` in pytest config

## Device Mapping

See `docs/device-mapping.md` for the complete property reference, including:
- All 33 properties the device responds to (17 official + 16 AC-inherited)
- Property name corrections discovered from APK (e.g., `DwatFul` not `WatFul`, `PM2P5` not `PM25`)
- Button-to-property mapping verified with physical remote
- Dehumidifier model family (138xx series) from APK `short_json_config.xml`
- Regional Gree cloud servers and MQTT topic structure

## Test Structure

- `tests/unit/` — Pure logic tests (models, protocol packets, crypto), no network
- `tests/integration/` — Requires a real device on the network (`POLPERRO_HOST` env var)
- `tests/functional/` — BDD scenarios with pytest-bdd (feature files in `features/`, step definitions in `step_definitions/`)
- Markers: `functional`, `bdd`, `integration`, `slow`
