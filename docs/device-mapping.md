# Polperro Device Property Mapping

Device: Lexent Polperro 30L (Gree protocol, model ID 13805, firmware V1.2.1)
MAC: 502cc626e9a5, IP: 192.168.2.8:7000

## Modes (Dmod)

The actual operating mode is controlled by `Dmod`, not `Mod`. `Mod` is accepted but has no visible effect on this device.

| Dmod | Mode |
|------|------|
| 2 | Dehumidify |
| 5 | Dry (Laundry) |
| 9 | Purify |

Values 0-1, 3-4, 6-8, 10-15 are accepted by firmware but produce no mode change (beep only).

## Fan Speed (WdSpd)

| WdSpd | Fan Speed |
|-------|-----------|
| 0 | Auto |
| 1 | Low |
| 3 | Medium |
| 5 | High |

Values 2 and 4 are unused (device skips even numbers for fan speed).

## Target Humidity (Dwet)

Encoded as a stepped value, not a direct percentage. Formula: **humidity% = (Dwet + 3) × 5**

| Dwet | Target % |
|------|----------|
| 3 | 30% |
| 4 | 35% |
| 5 | 40% |
| 6 | 45% |
| 7 | 50% |
| 8 | 55% |
| 9 | 60% |
| 10 | 65% |
| 11 | 70% |
| 12 | 75% |
| 13 | 80% |

Range: 30-80% in 5% steps. To convert: `Dwet = (humidity% / 5) - 3`

## Confirmed Button-to-Property Mapping

Verified by pressing physical remote buttons and reading state changes:

| Button | Property | Values |
|--------|----------|--------|
| Power | `Pow` | 0=off, 1=on |
| Mode (cycles) | `Dmod` | 2=Dehumidify, 5=Dry, 9=Purify |
| Fan speed (cycles) | `WdSpd` | 0=Auto, 1=Low, 3=Medium, 5=High |
| Humidity +/- | `Dwet` | 3-13 (30-80% in 5% steps) |
| Healthy | `Health` | 0=off, 1=on |
| Light | `Lig` | 0=off, 1=on |
| Swing | `SwUpDn` | 0=off, 1=on |
| Mute | `Quiet` | 0=off, 2=on |

## Healthy Button (UV / ION)

The physical Healthy button cycles through three sub-states on the display: UV only, ION only, UV+ION. However, the protocol only exposes a single `Health` property (0/1 toggle). The UV/ION distinction is **not readable via the Gree protocol** — `Health` stays `1` regardless of which sub-state is active.

`Air` (ioniser) is independently settable via protocol (`Air=0`/`1`) but:
- The physical Healthy button does NOT update `Air`
- Setting `Air` via protocol does NOT update the display

This appears to be a firmware limitation (tested on V1.2.1, firmware update pending).

## Official Cloud Columns (from Ewpe Smart APK)

The Ewpe Smart app (v1.25.1.3) defines the following status columns for model 13805 in `res/xml/short_json_config.xml`:

```
Pow, Dmod, Dwet, WdSpd, DwatFul, Lig, SwUpDn, Health, Quiet,
PM2P5, airQlt, DwatSen, ChildLock, AppTimer, AllErr, ModelType, Dfltr
```

### APK-discovered properties not in our original list

| Property | Code | Observed Value | Notes |
|----------|------|----------------|-------|
| Water full | DwatFul | 0 | **Correct name** (not `WatFul`) — 0=no, 1=tank full |
| PM2.5 | PM2P5 | 1 | **Correct name** (not `PM25`) — sensor IS present |
| Air quality | airQlt | 1 | Device-computed air quality level |
| Child lock | ChildLock | 0 | **Correct name** (not `SwhSlp`) |
| App timer | AppTimer | 0 | Timer feature, values TBD |
| All errors | AllErr | 0 | Error code register, 0=no errors |
| Model type | ModelType | 65536 | Device model identifier |

### Property name corrections

| Old (guessed) | Correct (from APK) | Notes |
|---------------|---------------------|-------|
| `WatFul` | `DwatFul` | Water full sensor |
| `PM25` | `PM2P5` | PM2.5 air quality sensor |
| `SwhSlp` | `ChildLock` | Child lock (SwhSlp also returns 0 but is AC-inherited) |
| `FilSig` | `Dfltr` | Filter status |

## All Supported Properties

33 properties respond to status queries (17 official + 16 extra):

### Official model 13805 properties

| Property | Code | Observed Values | Notes |
|----------|------|-----------------|-------|
| Power | Pow | 0, 1 | Confirmed |
| Dehumidifier mode | Dmod | 2, 5, 9 | Confirmed — see mode table |
| Target humidity | Dwet | 3-13 | Confirmed — see humidity table |
| Fan speed | WdSpd | 0, 1, 3, 5 | Confirmed — see fan table |
| Water full | DwatFul | 0 | 0=no, 1=tank full |
| Display light | Lig | 0, 1 | Confirmed |
| Swing up/down | SwUpDn | 0, 1 | Confirmed |
| UVC / Healthy | Health | 0, 1 | Confirmed toggle, UV/ION sub-state not exposed |
| Mute / Quiet | Quiet | 0, 2 | Confirmed — 0=off, 2=mute on |
| PM2.5 | PM2P5 | 1-3 | Not a raw µg/m³ value — same scale as airQlt |
| Air quality level | airQlt | 1-3 | 1=Excellent (green), 2=Good, 3=Bad (red). Confirmed with live sensor |
| Current humidity | DwatSen | 35-39 | Direct percentage, fluctuates |
| Child lock | ChildLock | 0 | 0=off, 1=on |
| App timer | AppTimer | 0 | Timer feature |
| All errors | AllErr | 0 | Error code register |
| Model type | ModelType | 65536 | Device model identifier |
| Filter status | Dfltr | 1 | Meaning unclear |

### Extra properties not in official cloud columns

These are NOT in the Ewpe Smart APK's column list for model 13805, but the device firmware responds to them. Categorised by usefulness.

#### Useful — included in library's STATUS_COLUMNS_EXTENDED

| Property | Code | Observed Values | Notes |
|----------|------|-----------------|-------|
| Temperature sensor | TemSen | 62-63 | Raw value with -40 offset = ~22-23°C. Working sensor, inexplicably omitted from cloud columns |
| Temperature unit | TemUn | 0 | 0=Celsius, 1=Fahrenheit. Determines how TemSen is interpreted |
| Ioniser | Air | 0 | Settable via protocol but display doesn't update (firmware V1.2.1 bug) |
| Turbo | Tur | 0 | Not yet tested via button |

#### AC-inherited — respond but not useful for dehumidifier

| Property | Code | Observed Values | Notes |
|----------|------|-----------------|-------|
| Sleep lock (AC) | SwhSlp | 0 | AC-inherited, use `ChildLock` instead |
| Mode (AC) | Mod | 0 | No visible effect on dehumidifier, use `Dmod` |
| Blow / X-Fan | Blo | 0 | AC feature, not applicable |
| Sleep mode | SlpMod | 0 | AC feature |
| Noise setting | NoiseSet | 0 | Always 0 |
| Heat/cool type | HeatCoolType | 1 | AC-inherited, unused |
| Stage heat | StHt | 0 | AC-inherited, unused |
| Save state | SvSt | 0 | Unknown purpose |
| Assist heat | AssHt | 0 | AC-inherited, unused |
| CO2 | CO2 | 0 | Sensor not present on this model |
| Temp recovery | TemRec | 0 | AC-inherited, unused |
| Swing left/right | SwingLfRig | 0 | Hardware not present on this model |
| VOC | VOC | 0 | No VOC sensor — app "Odor: Normal" is derived from airQlt, not a separate reading |
| VOC control | VocCtl | 0 | Responds but no sensor present |

## Dehumidifier Model Family (from APK)

The Ewpe Smart APK defines these dehumidifier models (138xx series):

| Model ID | Status Columns |
|----------|----------------|
| 13800 | Pow, Dmod, Dwet, host, name, AllErr |
| 13802 | + TemSen |
| 13803 | + TemSen, DwatFul, vender |
| 13804 | + TemSen, DwatFul |
| **13805** | **Full: Pow, Dmod, Dwet, WdSpd, DwatFul, Lig, SwUpDn, Health, Quiet, PM2P5, airQlt, DwatSen, ChildLock, AppTimer, AllErr, ModelType, Dfltr** |

## Regional Gree Cloud Servers

From APK resources.arsc:

| Server | Region |
|--------|--------|
| augrih.gree.com | Australia |
| eugrih.gree.com | Europe |
| hkgrih.gree.com | Hong Kong |
| megrih.gree.com | Middle East |
| nagrih.gree.com | North America |
| sagrih.gree.com | South America |
| tmpgrih.gree.com | Staging/temp |

MQTT broker: mqtt.gree.com (resolves to 106.53.16.134)

## MQTT Topic Structure (from APK)

Subscribe topics found in resources.arsc:
- `Subscribe_Topic_AiEvent`
- `Subscribe_Topic_Aisensor`
- `Subscribe_Topic_Connect`
- `Subscribe_Topic_FamilyEngine`
- `Subscribe_Topic_Global_AiEvent`
- `Subscribe_Topic_HomeBroadcast`
- `Subscribe_Topic_HomeScene`
- `Subscribe_Topic_Jpush`
- `Subscribe_Topic_Publish`
- `Subscribe_Topic_Response`
- `Subscribe_Topic_Stutas` (sic — status misspelled)

The actual topic paths are in the encrypted DEX (jiagu-protected) and not extractable via static analysis.

## Still to test

- `ChildLock` — via button
- `Tur` (turbo) — via button
- `Quiet` value `1` — is there a quiet level between off and mute?
- `PM2P5` — what values does it report with varying air quality?
- `airQlt` — what is the classification scale?
- `AppTimer` — how does the timer work?
- `DwatFul` — confirm value changes to 1 when tank is full
- Healthy button behaviour after firmware update
