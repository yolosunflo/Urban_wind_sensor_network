"""Bytes -> Measurement. Mirror of firmware/src/PayloadCodec.cpp (see docs/payload_format.md)."""
import struct
from .config import SETTINGS as S, SERVER_SPEED_CALIBRATION
from .models import Uplink, Measurement, QualityFlag

_FMT = ">BHHHHBhBB"          # 14 bytes, big-endian
_SIZE = struct.calcsize(_FMT)
_TEMP_NA = -32768
_DIR_NA = 0xFFFF      # firmware DIR_NA: no direction this window, the speed is still valid


class PayloadDecoder:
    SUPPORTED_VERSIONS = {1}

    def decode(self, up: Uplink) -> Measurement:
        """
        Unpacks the 14 bytes, checks the length and payload version, and applies the 
        scaling to produce a Measurement. 
        
        Raises an error if the message is malformed.
        """
        if len(up.payload) < _SIZE:
            raise ValueError(f"payload too short: {len(up.payload)} bytes")
        (ver, seq, mean, gust, direction,
         std, temp, batt, flags) = struct.unpack(_FMT, up.payload[:_SIZE])
        if ver not in self.SUPPORTED_VERSIONS:
            raise ValueError(f"unsupported payload version {ver}")
        if not S.battery_monitoring:                    # nothing measures the battery on our nodes
            flags &= ~int(QualityFlag.LOW_BATTERY)
        if direction == _DIR_NA:
            flags |= int(QualityFlag.DIR_FAULT)
        m = Measurement(
            device_id=up.device_id,
            ts=up.received_at,
            seq=seq,
            mean_speed_ms=mean * S.speed_lsb_ms,
            gust_ms=gust * S.speed_lsb_ms,
            mean_dir_deg=None if direction == _DIR_NA else direction * S.dir_lsb_deg,
            std_speed_ms=std * S.std_lsb_ms,
            temp_c=None if temp == _TEMP_NA else temp * S.temp_lsb_c,
            battery_v=S.battery_offset_v + batt * S.battery_lsb_v if S.battery_monitoring else None,
            flags=QualityFlag(flags),
        )
        cal = SERVER_SPEED_CALIBRATION.get(up.device_id)
        if cal:                     # the node sent pulses per second: turn them into m/s here
            gain, offset = cal
            m.mean_speed_ms = max(0.0, gain * m.mean_speed_ms + offset) if m.mean_speed_ms > 0 else 0.0
            m.gust_ms = max(0.0, gain * m.gust_ms + offset) if m.gust_ms > 0 else 0.0   # like the firmware: never < 0
            m.std_speed_ms = gain * m.std_speed_ms
        return m
