"""Central configuration. The TTN app ID and API key have team defaults here (private repo,
prototype); an environment variable TTN_APP_ID / TTN_API_KEY still overrides them."""
import os
from dataclasses import dataclass

MODE = os.getenv("UWSN_MODE", "live")   # fake | live | demo | final


@dataclass(frozen=True)
class Settings:
    # TTN (The Things Network) MQTT
    ttn_host: str = os.getenv("TTN_HOST", "eu1.cloud.thethings.network")
    ttn_port: int = 8883
    ttn_app_id: str = os.getenv("TTN_APP_ID", "uwsn-app")   # team TTN application (prototype: shared on purpose)
    ttn_api_key: str = os.getenv("TTN_API_KEY", "NNSXS.BDS5V3ZKEQQXKLDW6ZGK7AR2UOYAMPX2EGNH4XA.H6XTRDQTVUMVNTGXL77C7VMR2ZIBAWBS4B7O34DV7GUNET32HV2A")

    DATABASES = {
        "fake":  "fake.sqlite",    # the fake data that doesn't evolve
        "live":  "live.sqlite",    # live tests with the Wio
        "demo":  "demo.sqlite",    # presentations: node flashed with DEMO_MODE 1 (one uplink / 15 s)
        "final": "final.sqlite",   # the real measurements at the end
    }
    db_path: str = DATABASES[MODE]

    # Payload scaling: MUST match firmware/include/config.h
    speed_lsb_ms: float = 0.01
    dir_lsb_deg: float = 0.1
    std_lsb_ms: float = 0.05
    temp_lsb_c: float = 0.01
    battery_offset_v: float = 2.0
    battery_lsb_v: float = 0.01

    # Downlink (calibration commands): MUST match firmware/include/config.h
    uplink_port: int = 1
    downlink_port: int = 2
    calib_gain_lsb: float = 0.0001       # m/s per Hz
    calib_offset_lsb_ms: float = 0.001   # m/s
    calib_dir_lsb_deg: float = 0.1       # deg
    calib_temp_lsb_c: float = 0.01       # C

    # Validation thresholds
    # interval between uplinks: MUST match WINDOW_S in config.h. UWSN_WINDOW_S=15 for a demo-flashed node in live mode
    window_s: int = int(os.getenv("UWSN_WINDOW_S", 15 if MODE == "demo" else 600))
    max_speed_ms: float = 60.0
    max_jump_ms: float = 15.0      # spike threshold between consecutive windows
    temp_min_c: float = -20.0
    temp_max_c: float = 60.0
    max_temp_jump_c: float = 5.0   # max change between two 10-min windows
    stuck_windows: int = 6         # identical values -> sensor stuck
    low_battery_v: float = 3.3
    # Our nodes have no battery divider on A3 yet: what they send as battery voltage is noise.
    # False = ignore it everywhere (no voltage, no low-battery flag). True once the divider is wired.
    battery_monitoring: bool = False
    recalibration_days: int = 180

SETTINGS = Settings()

# Speed calibration applied by the SERVER, for nodes that did not receive their calibration downlink.
# device_id -> (gain m/s per Hz, offset m/s), same meaning as build_downlink(gain=..., offset_ms=...).
# Only for nodes still on the default calibration (gain 1, offset 0): if the node later receives the
# downlink, remove its line here, or the correction is applied twice.
SERVER_SPEED_CALIBRATION = {
    "node-1": (3.0645, -1.058),
    "node-2": (2.4233, 2.298),
}
