"""Data classes shared by every module. Pure data, no logic."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import IntFlag
from typing import Optional


class QualityFlag(IntFlag):
    """Bits 0-7 mirror the firmware flags, bits 8+ are added by the server."""
    OK = 0
    OUT_OF_RANGE = 1 << 0
    STUCK = 1 << 1
    SPIKE = 1 << 2
    LOW_BATTERY = 1 << 3
    CALIBRATION_DUE = 1 << 4
    SENSOR_FAULT = 1 << 5
    FEW_SAMPLES = 1 << 6
    TEMP_FAULT = 1 << 7

    # server-only
    MISSING_BEFORE = 1 << 8      # packets lost before this one
    DRIFT_SUSPECTED = 1 << 9     # disagrees with reference station
    DIR_FAULT = 1 << 10          # the node sent no direction (AS5600 not answering): speed still usable

# Flags that make the WIND values unreliable. Temperature faults are not included on purpose.
# Kept as a plain int: pandas 3 refuses `column & QualityFlag(...)` (it sees the flag as a list).
UNUSABLE_WIND_MASK = int(QualityFlag.SPIKE | QualityFlag.OUT_OF_RANGE | QualityFlag.STUCK |
                         QualityFlag.SENSOR_FAULT | QualityFlag.DRIFT_SUSPECTED)
TEMP_FAULT_MASK = int(QualityFlag.TEMP_FAULT)

def flag_text(value: int) -> str:
    """Readable list of the flags set in a measurement, e.g. 'Spike, Low battery'."""
    names = [f.name.replace("_", " ").capitalize() for f in QualityFlag if f and value & f]
    return ", ".join(names) or "OK"

@dataclass
class SensorMeta:
    device_id: str
    lat: float
    lon: float
    height_m: float
    site_description: str = ""
    installed_at: Optional[datetime] = None


@dataclass
class Uplink:
    """Raw message as received from the network, before decoding."""
    device_id: str
    received_at: datetime
    payload: bytes
    rssi: Optional[float] = None
    snr: Optional[float] = None


@dataclass
class Measurement:
    """One decoded window, in physical units."""
    device_id: str
    ts: datetime
    seq: int
    mean_speed_ms: float
    gust_ms: float
    mean_dir_deg: Optional[float]   # None when the node had no direction (DIR_FAULT)
    std_speed_ms: float
    temp_c: Optional[float]
    battery_v: Optional[float]      # None when battery monitoring is off (config.py)
    flags: QualityFlag = QualityFlag.OK

    @property
    def is_usable(self) -> bool:
        """True if no serious wind flag is set"""
        return not (self.flags & UNUSABLE_WIND_MASK)

    @property
    def has_valid_temp(self) -> bool:
        """A temperature fault does not invalidate the wind data, only the temperature."""
        return self.temp_c is not None and not (self.flags & QualityFlag.TEMP_FAULT)
