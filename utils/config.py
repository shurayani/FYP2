"""Central configuration. Secrets are read from environment variables / .env
(never hard-coded) as required by NFR14."""
import os
import shutil
import sys
import time
from pathlib import Path

# Dates and times follow Malaysia, also on a hosted server whose clock runs in UTC (Streamlit Cloud):
# otherwise "today" would still be yesterday until 8 am and the greeting would say "Good evening" in the morning.
if hasattr(time, "tzset") and not os.environ.get("TZ"):
    os.environ["TZ"] = os.getenv("IPECS_TZ", "Asia/Kuala_Lumpur")
    time.tzset()

# CODE_DIR holds the program files. BASE_DIR holds what the app writes (.env, data/, receipts/).
# They are the same folder when IPECS runs from the source code. In the desktop app (IPECS.exe, see desktop/)
# the program folder may be read-only, so everything the app writes goes to a per-user folder instead:
# Windows %LOCALAPPDATA%\IPECS, macOS ~/Library/Application Support/IPECS, Linux ~/.local/share/IPECS.
CODE_DIR = Path(__file__).resolve().parent.parent
IS_DESKTOP = bool(getattr(sys, "frozen", False)) or os.getenv("IPECS_DESKTOP", "").strip() == "1"


def user_home() -> Path:
    if os.getenv("IPECS_HOME", "").strip():
        return Path(os.environ["IPECS_HOME"].strip())
    if sys.platform == "win32":
        base = Path(os.getenv("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.getenv("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return base / "IPECS"


BASE_DIR = user_home() if IS_DESKTOP else CODE_DIR
ENV_FILE = BASE_DIR / ".env"


def _read_env_file(path: Path) -> dict:
    """Read KEY=VALUE lines from .env ourselves, so the keys load even when python-dotenv is missing or the file
    was saved as UTF-8 with BOM / UTF-16 (Windows Notepad / PowerShell 'echo > .env' do this)."""
    if not path.exists():
        return {}
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-16"):
        try:
            text = raw.decode(enc)
            if "=" in text:
                break
        except UnicodeDecodeError:
            continue
    else:
        return {}
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.replace("export ", "").strip()
        val = val.split(" #")[0].strip().strip('"').strip("'")
        out[key] = val
    return out


for _k, _v in _read_env_file(ENV_FILE).items():   # values already set in the system environment win
    if _v and not os.environ.get(_k):
        os.environ[_k] = _v

DATA_DIR = BASE_DIR / "data"
if os.getenv("IPECS_CLOUD", "").strip() == "1":       # cloud: keep data outside the code folder
    DATA_DIR = Path(os.getenv("IPECS_DATA_DIR", "") or (Path.home() / ".ipecs_data"))
RECEIPT_DIR = BASE_DIR / "receipts"
TRAINING_DIR = CODE_DIR / "training"          # read-only training data ships with the program
DB_PATH = DATA_DIR / "ipecs.db"
MODEL_PATH = DATA_DIR / "nb_model.pkl"
VECTORIZER_PATH = DATA_DIR / "tfidf_vectorizer.pkl"
DATASET_PATH = TRAINING_DIR / "receipt_dataset.csv"

for _d in (DATA_DIR, RECEIPT_DIR):
    _d.mkdir(parents=True, exist_ok=True)

if IS_DESKTOP and DATA_DIR != CODE_DIR / "data":   # first start of the desktop app: copy the trained models over
    for _src in (CODE_DIR / "data").glob("*.pkl"):
        if not (DATA_DIR / _src.name).exists():
            shutil.copy2(_src, DATA_DIR / _src.name)

# --- External services (all optional: the app works fully offline without them)
# PLATFORM. The hosted copy (Streamlit Community Cloud, IPECS_CLOUD = "1") is the MOBILE version: a lighter set of
# pages for scanning receipts and checking spending on the go, and NO administrator access. The copy installed on
# the laptop is the FULL version (all modules + Admin Panel, works offline). IPECS_PLATFORM = laptop / mobile
# overrides this, e.g. to test the mobile version on the laptop.
_default_platform = "mobile" if os.getenv("IPECS_CLOUD", "").strip() == "1" else "laptop"
IS_MOBILE = os.getenv("IPECS_PLATFORM", _default_platform).strip().lower() == "mobile"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash").strip()
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite").strip()   # used when the main model is busy
# Google retires old model names from time to time (HTTP 404 "no longer available"). If the chosen model is
# gone, IPECS moves on to these, in order, so receipt scanning keeps working without a code change.
GEMINI_RESERVE_MODELS = ["gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-flash-latest"]
GEMINI_TIMEOUT = float(os.getenv("GEMINI_TIMEOUT", "20"))   # seconds before falling back (NFR13)

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip()

# --- Hard-coded administrator (Figure 9: single admin, username "admin")
ADMIN_USERNAME = "admin"
ADMIN_EMAIL = "admin@ipecs.local"
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

# --- Business rules taken from the report
# Change these numbers to change the behaviour of the whole app (no other code needs to change).
ANOMALY_Z_THRESHOLD = 2.0          # |Z| > 2.0 (FR10)
MIN_SAMPLES_FOR_ZSCORE = 5         # need a few transactions in a category for a meaningful baseline
MIN_MONTHS_FOR_FORECAST = 3        # Prophet needs some history per category
MAX_UPLOAD_MB = 10                 # receipts: JPEG/PNG up to 10 MB   # checked in validate_upload()
MIN_F1_THRESHOLD = 0.80            # NFR02   # pass mark printed by  python app.py train
MIN_WEEKS_FOR_FORECAST = 3          # short-history mode: weekly Prophet when < 3 months of data
LOW_CONFIDENCE_THRESHOLD = 0.40     # below this the user is asked to double-check the category
                                    # (re-tune after retraining: Naive Bayes probabilities depend on the dataset)
ITEM_DATASET_PATH = TRAINING_DIR / "receipt_items_dataset.csv"
ITEM_MODEL_PATH = DATA_DIR / "item_model.pkl"
ITEM_VECTORIZER_PATH = DATA_DIR / "item_vectorizer.pkl"
ITEM_MIN_CONF = 0.40                # below this the item model stays silent
