"""Share retrained model files between the laptop and the hosted version through Supabase Storage.

The admin retrains on the laptop (src/retrain.py). The accepted model files are uploaded to the private storage
bucket under models/, with a version number in app_settings ('model_version'). The hosted server checks that
number at most every 10 minutes and downloads the files when it changed, so every user gets the same model.
Only the admin's service key can write to the private bucket."""
import time

from utils.config import DATA_DIR, ITEM_MODEL_PATH, ITEM_VECTORIZER_PATH, MODEL_PATH, VECTORIZER_PATH

_FILES = [MODEL_PATH, VECTORIZER_PATH, ITEM_MODEL_PATH, ITEM_VECTORIZER_PATH]
_VERSION_FILE = DATA_DIR / "model_version.txt"
_CHECK_EVERY = 600
_last_check = 0.0


def _client():
    try:
        from src import sync_manager
        from src.ocr_module import is_online
        if not sync_manager.is_configured() or not is_online(1.5):
            return None
        return sync_manager.get_client()
    except Exception:
        return None


def _bucket():
    from src import image_store
    return image_store._bucket()


def _local_version() -> str:
    try:
        return _VERSION_FILE.read_text(encoding="utf-8").strip()
    except Exception:
        return ""


def publish() -> bool:
    """Upload the current model files and raise the shared version number. Returns True when done."""
    client = _client()
    if client is None:
        return False
    try:
        b = _bucket()
        for p in _FILES:
            if p.exists():
                b.upload(f"models/{p.name}", p.read_bytes(), {"content-type": "application/octet-stream", "upsert": "true"})
        version = str(int(time.time()))
        from src import db_manager as db
        client.table("app_settings").upsert({"key": "model_version", "value": version, "updated_at": db.now()}).execute()
        _VERSION_FILE.parent.mkdir(parents=True, exist_ok=True)
        _VERSION_FILE.write_text(version, encoding="utf-8")
        return True
    except Exception:
        return False


def refresh_if_newer(force=False) -> bool:
    """Hosted version: download the shared model files when their version changed. Returns True when new files
    were loaded. Cheap to call often: it asks Supabase at most every 10 minutes."""
    global _last_check
    if not force and time.time() - _last_check < _CHECK_EVERY:
        return False
    _last_check = time.time()
    client = _client()
    if client is None:
        return False
    try:
        rows = client.table("app_settings").select("value").eq("key", "model_version").limit(1).execute().data
        if not rows or rows[0]["value"] == _local_version():
            return False
        b = _bucket()
        for p in _FILES:
            data = b.download(f"models/{p.name}")
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        _VERSION_FILE.write_text(rows[0]["value"], encoding="utf-8")
        from src import classifier, item_classifier
        classifier._load()
        item_classifier._model = item_classifier._vec = None
        item_classifier._failed = False
        return True
    except Exception:
        return False
