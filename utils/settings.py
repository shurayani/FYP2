"""Settings the admin can change from the Admin Panel (stored in data/settings.json on this computer).
Only one for now: the anomaly threshold. The value in config.py (2.0, FR10) is the default and the lowest allowed."""
import json

from utils.config import ANOMALY_Z_THRESHOLD, DATA_DIR

_PATH = DATA_DIR / "settings.json"
Z_MIN, Z_MAX = ANOMALY_Z_THRESHOLD, 3.5


def _load() -> dict:
    try:
        return json.loads(_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def z_threshold() -> float:
    """Current anomaly threshold: |Z| above this value creates an alert."""
    try:
        return min(Z_MAX, max(Z_MIN, float(_load().get("z_threshold", ANOMALY_Z_THRESHOLD))))
    except (TypeError, ValueError):
        return ANOMALY_Z_THRESHOLD


def set_z_threshold(value: float):
    data = _load()
    data["z_threshold"] = round(min(Z_MAX, max(Z_MIN, float(value))), 2)
    _PATH.parent.mkdir(parents=True, exist_ok=True)
    _PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
