"""Photos of the sensors where they hang, uploaded from the dashboard and shown in the map card.

Stored as files in uwsn/dashboard/static/photos/<device_id>.jpg, not in the database, and served by
Streamlit's static file serving (server.enableStaticServing in .streamlit/config.toml)."""
from __future__ import annotations

import re
from pathlib import Path

from PIL import Image, ImageOps

FOLDER = Path(__file__).parent / "static" / "photos"
MAX_BYTES = 20 * 1024 * 1024
MAX_SIDE = 1400                 # pixels; the card shows the photo about 360 px wide


def _path(device_id: str) -> Path:
    return FOLDER / f"{re.sub(r'[^A-Za-z0-9_-]', '_', device_id)}.jpg"


def url(device_id: str) -> str | None:
    """Address of the photo for the browser, or None when the sensor has no photo."""
    p = _path(device_id)
    return f"./app/static/photos/{p.name}?v={int(p.stat().st_mtime)}" if p.exists() else None


def save(device_id: str, file) -> None:
    """Store an uploaded picture as a JPEG of sensible size. Raises ValueError if it is not a picture."""
    try:
        img = ImageOps.exif_transpose(Image.open(file)).convert("RGB")      # phones store the rotation apart
    except Exception as exc:
        raise ValueError("This file is not a picture the dashboard can read.") from exc
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    FOLDER.mkdir(parents=True, exist_ok=True)
    img.save(_path(device_id), "JPEG", quality=85)


def remove(device_id: str) -> None:
    _path(device_id).unlink(missing_ok=True)
