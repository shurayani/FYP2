"""Receipt extraction with Gemini (Module 2, FR03, Section 5.6.3).

1. OpenCV reads the photo, shrinks it (longest side <= 1600 px) and saves it as JPEG quality 80.
2. Gemini reads the image and returns merchant, date, total and the purchased items as JSON.
3. The fields are checked (preprocessor) and the item categories are checked by the item classifier.

Receipt scanning needs an internet connection. When Gemini cannot be used (offline, no API key, quota, timeout,
invalid answer) the user is told why and asked to use the Manual Data Form instead - IPECS keeps working offline
for everything else (manual entry, budgets, reports, alerts, forecasts).
"""
import socket
import time

import cv2
import numpy as np

from src import item_classifier, preprocessor
from utils import gemini_helper
from utils.gemini_helper import NetworkError, ParseError, QuotaError

MANUAL_HINT = "You can still add this receipt with the Manual Data Form."


class NotAReceipt(Exception):
    """The photo is not a receipt, or nothing could be read from it (the message is shown to the user)."""


class ScanUnavailable(Exception):
    """Gemini cannot be used right now (offline, no key, quota, timeout ...). The message is shown to the user."""


# ---------------------------------------------------------------- connectivity
def is_online(timeout: float = 2.0) -> bool:
    for host, port in (("1.1.1.1", 53), ("8.8.8.8", 53), ("generativelanguage.googleapis.com", 443)):
        try:
            socket.create_connection((host, port), timeout=timeout).close()
            return True
        except OSError:
            continue
    return False


# ---------------------------------------------------------------- image preparation (OpenCV)
def decode_image(data: bytes):
    arr = np.frombuffer(data, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not read the image file.")
    return img


def to_jpeg_bytes(img, max_side: int = 1600, quality: int = 80) -> bytes:
    """Resize (longest side at most 1600 px) + JPEG quality 80: smaller upload, faster and cheaper Gemini call,
    text still readable."""
    h, w = img.shape[:2]
    scale = max_side / max(h, w)
    if scale < 1:
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return buf.tobytes()


# ---------------------------------------------------------------- extraction
def extract_receipt(image_bytes: bytes, categories=None) -> dict:
    """Returns {merchant, date, amount, complete, engine, raw_text, seconds, note, items}.
    Raises NotAReceipt (photo is not a receipt / unreadable) or ScanUnavailable (Gemini cannot be used now)."""
    t0 = time.time()
    img = decode_image(image_bytes)

    if not gemini_helper.is_configured():
        raise ScanUnavailable("Receipt scanning is not set up (no Gemini API key). " + MANUAL_HINT)
    if not is_online():
        raise ScanUnavailable("No internet connection. Receipt scanning needs the internet. " + MANUAL_HINT)

    try:
        data = gemini_helper.extract_receipt_fields(to_jpeg_bytes(img), categories)
    except (NetworkError, QuotaError, ParseError) as e:
        raise ScanUnavailable(f"The receipt could not be read right now ({str(e).rstrip(' .-')}). "
                              "Please try again in a minute. " + MANUAL_HINT)

    if str(data.get("is_receipt")).strip().lower() == "false":
        raise NotAReceipt("This photo does not look like a receipt. Please upload or take a photo of a receipt or bill.")
    if data.get("amount") is None and data.get("merchant") is None:
        raise NotAReceipt("Nothing could be read from this photo. Please take a clear, well-lit photo of the whole receipt.")

    fields = preprocessor.validate_structured(data)
    fields.update(engine="gemini", raw_text=str(data), seconds=round(time.time() - t0, 2), note="",
                  items=item_classifier.classify_items(
                      preprocessor.validate_items(data.get("items"), categories or []), categories))
    return fields
