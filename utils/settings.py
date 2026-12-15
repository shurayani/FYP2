"""Settings the admin can change from the Admin Panel. Only one for now: the anomaly threshold.

The value is kept in Supabase (table app_settings) so the laptop and the hosted phone version use the same
threshold, with a copy in data/settings.json for when Supabase cannot be reached. The value in config.py
(2.0, FR10) is the default and the lowest allowed."""
import json
import time

from utils.config import ANOMALY_Z_THRESHOLD, DATA_DIR

_PATH = DATA_DIR / "settings.json"
Z_MIN, Z_MAX = ANOMALY_Z_THRESHOLD, 3.5
_cache = {"at": 0.0, "value": None}
_TTL = 120                                    # ask Supabase at most every 2 minutes


def _load() -> dict:
    try:
        return json.loads(_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_local(data: dict):
    _PATH.parent.mkdir(parents=True, exist_ok=True)
    _PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _client():
    try:
        from src import sync_manager
        from src.ocr_module import is_online
        if not sync_manager.is_configured() or not is_online(1.5):
            return None
        return sync_manager.get_client()
    except Exception:
        return None


def _clamp(v) -> float:
    return round(min(Z_MAX, max(Z_MIN, float(v))), 2)


def z_threshold() -> float:
    """Current anomaly threshold: |Z| above this value creates an alert."""
    if _cache["value"] is not None and time.time() - _cache["at"] < _TTL:
        return _cache["value"]
    value = None
    client = _client()
    if client is not None:
        try:
            rows = client.table("app_settings").select("value").eq("key", "z_threshold").limit(1).execute().data
            if rows:
                value = _clamp(rows[0]["value"])
                data = _load()
                if data.get("z_threshold") != value:          # keep the offline copy up to date
                    data["z_threshold"] = value
                    _save_local(data)
        except Exception:
            value = None                                       # table missing / offline: use the local copy
    if value is None:
        try:
            value = _clamp(_load().get("z_threshold", ANOMALY_Z_THRESHOLD))
        except (TypeError, ValueError):
            value = ANOMALY_Z_THRESHOLD
    _cache.update(at=time.time(), value=value)
    return value


def set_z_threshold(value: float) -> bool:
    """Save the threshold here and in Supabase. Returns True when every device will use it (Supabase saved)."""
    v = _clamp(value)
    data = _load()
    data["z_threshold"] = v
    _save_local(data)
    _cache.update(at=time.time(), value=v)
    client = _client()
    if client is None:
        return False
    try:
        from src import db_manager as db
        client.table("app_settings").upsert({"key": "z_threshold", "value": str(v), "updated_at": db.now()}).execute()
        return True
    except Exception:
        return False
