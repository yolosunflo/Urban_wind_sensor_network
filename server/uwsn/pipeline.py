"""Whole process: uplink -> decode -> validate -> store."""
import logging
from .decoder import PayloadDecoder
from .models import Uplink
from .storage import Repository
from .validation import DataValidator

log = logging.getLogger(__name__)


class Pipeline:
    """
    Called for every message: save the raw message, decode it, validate it, save the result. 
    A malformed message is logged and skipped instead of crashing the program.
    """
    def __init__(self, repo: Repository, decoder: PayloadDecoder, validator: DataValidator):
        self.repo, self.decoder, self.validator = repo, decoder, validator

    def handle_uplink(self, up: Uplink) -> None:
        self.repo.save_uplink(up)                  # always keep the raw message
        try:
            m = self.decoder.decode(up)
        except ValueError as e:
            log.warning("bad payload from %s: %s", up.device_id, e)
            return
        m = self.validator.validate(m)
        self.repo.save_measurement(m)
        log.info("stored %s seq %d: %.2f m/s (gust %.2f), %s, %s, %s, rssi %s, flags: %s",
                 m.device_id, m.seq, m.mean_speed_ms, m.gust_ms,
                 "no direction" if m.mean_dir_deg is None else f"{m.mean_dir_deg:.0f} deg",
                 "no temp" if m.temp_c is None else f"{m.temp_c:.2f} C",
                 "no battery" if m.battery_v is None else f"{m.battery_v:.2f} V",
                 up.rssi, m.flags.name if m.flags else "OK")
