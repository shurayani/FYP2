"""Wrapper for every call to the Gemini AI API (Section 5.3 / 5.6.3 / 5.6.8).
Uses the public REST endpoint through `requests`, HTTPS only. The key comes from the environment."""
import base64
import json
import re
import time

import requests

from utils.config import GEMINI_API_KEY, GEMINI_FALLBACK_MODEL, GEMINI_MODEL, GEMINI_RESERVE_MODELS, GEMINI_TIMEOUT

LAST_MODEL_USED = GEMINI_MODEL   # the model that answered last (shown in the admin Gemini test)

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class NetworkError(Exception):
    pass


class QuotaError(Exception):
    pass


class ParseError(Exception):
    pass


def is_configured() -> bool:
    return bool(GEMINI_API_KEY)


def _google_message(r) -> str:
    """Google's own error explanation from a failed response (never contains the API key)."""
    try:
        msg = r.json().get("error", {}).get("message", "")
    except ValueError:
        msg = ""
    return " ".join(str(msg).split())[:220]


def _body(model, parts, json_mode):
    """Request body for one model. Gemini 3.x models "think" before answering (3.5 Flash defaults to MEDIUM),
    which can take longer than the timeout for a receipt photo. Reading a receipt needs no reasoning, so
    thinking is set to MINIMAL for 3.x models. Google also advises not to change temperature on 3.x."""
    body = {"contents": [{"parts": parts}]}
    cfg = {}
    if json_mode:
        cfg["responseMimeType"] = "application/json"            # JSON only
    if model.startswith("gemini-3"):
        cfg["thinkingConfig"] = {"thinkingLevel": "minimal"}
    elif json_mode:
        cfg["temperature"] = 0                                 # older models: same answer every time
    if cfg:
        body["generationConfig"] = cfg
    return body


def _call(parts, json_mode=False, timeout=None):
    if not GEMINI_API_KEY:
        raise NetworkError("GEMINI_API_KEY is not set")
    wait = timeout or GEMINI_TIMEOUT
    # Retry plan: busy (HTTP 5xx) -> wait 1.5 s and try the same model again; quota (429) or too slow (timeout)
    # -> the backup model (GEMINI_FALLBACK_MODEL); model retired (404) -> the reserve models as well.
    plan = [GEMINI_MODEL, GEMINI_MODEL]
    if GEMINI_FALLBACK_MODEL and GEMINI_FALLBACK_MODEL != GEMINI_MODEL:
        plan.append(GEMINI_FALLBACK_MODEL)
    reserves = [m for m in GEMINI_RESERVE_MODELS if m not in plan]
    r = None
    timed_out = False
    tried = []
    i = 0
    while i < len(plan):
        model = plan[i]
        if i == 1 and model == plan[0]:
            if timed_out or r is None or r.status_code in (404, 429):
                i += 1
                continue                                  # retired, out of quota or too slow: go to the backup
            time.sleep(1.5)
        tried.append(model)
        try:
            r = requests.post(ENDPOINT.format(model=model), json=_body(model, parts, json_mode),
                              headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
                              timeout=wait)
            timed_out = False
        except requests.Timeout:
            timed_out, r = True, None
            i += 1
            continue
        except requests.ConnectionError:
            raise NetworkError("could not connect to the Gemini server")
        if r.status_code == 404 and reserves:
            plan.extend(reserves)                         # the model was retired: fall through to the reserves
            reserves = []
        if r.status_code not in (404, 429, 500, 502, 503, 504):
            break
        i += 1
    global LAST_MODEL_USED
    LAST_MODEL_USED = tried[-1] if tried else GEMINI_MODEL
    if r is None:
        raise NetworkError(f"took longer than {wait:g} s (tried {', '.join(dict.fromkeys(tried))})")
    # Turn HTTP errors into three exception types. extract_receipt() catches all three and tells the user to use the Manual Data Form.
    if r.status_code == 200:
        pass
    elif r.status_code == 429:
        raise QuotaError("quota used up or too many requests (HTTP 429) - " + _google_message(r))
    elif r.status_code in (400, 401, 403):
        raise QuotaError(f"API key or permission problem (HTTP {r.status_code}) - " + _google_message(r))
    elif r.status_code == 404:
        raise NetworkError(f"no Gemini model could be reached (HTTP 404; tried {', '.join(dict.fromkeys(tried))}) - "
                           "set GEMINI_MODEL to a current model. " + _google_message(r))
    elif r.status_code in (500, 502, 503, 504):
        raise NetworkError(f"the Gemini service is busy (HTTP {r.status_code}), please try again in a minute - "
                           + _google_message(r))
    else:
        raise NetworkError(f"HTTP {r.status_code} - " + _google_message(r))
    try:
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, ValueError):
        raise ParseError("Unexpected Gemini response")


def extract_receipt_fields(jpeg_bytes: bytes, categories=None) -> dict:
    """Send the (resized, compressed) receipt image; get merchant / date / total AND the purchased items,
    each with a category chosen from `categories`, back as JSON."""
    cats = ", ".join(f'"{c}"' for c in (categories or []))
    prompt = ("You are reading a Malaysian retail receipt. Return ONLY a JSON object with keys: "
              '"is_receipt" (true only if the image shows a shop receipt, invoice or bill; false for anything else), '
              '"merchant" (store name, string), "date_text" (the receipt date exactly as printed, string), '
              '"date" (YYYY-MM-DD; Malaysian receipts print DD/MM/YYYY, so 04/10/2026 is 4 October 2026), '
              '"amount" (the FINAL amount actually paid in MYR, after any discount or voucher, number), '
              '"items" (array of purchased line items, each {"name": string, "amount": number (line total in MYR as printed, BEFORE any discount on that item), "discount": number (a discount or promotion printed for THIS item, as a positive number; 0 if none), '
              '"category": string}). '
              + (f"Choose each item's category from exactly this list: [{cats}]. " if cats else "")
              + "Choose the category by what the ITEM is, not by the type of shop (e.g. bread bought at a petrol "
                "station is food/groceries, not transport). If nothing fits perfectly use the closest category, but if an "
                "item name is only a code, number or abbreviation you cannot understand, set its category to null "
                "instead of guessing. "
                "Do not list tax, rounding, discounts, vouchers, promo codes, delivery fee, platform fee, service charge, "
                "payment lines or totals as items. "
                "Use null (or an empty items array) for anything you cannot read.")
    parts = [{"text": prompt},
             {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(jpeg_bytes).decode()}}]
    text = _call(parts, json_mode=True)
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    try:
        data = json.loads(text)
    except ValueError:
        raise ParseError("Gemini returned invalid JSON")
    if not isinstance(data, dict):
        raise ParseError("Gemini returned unexpected JSON")
    return data


def generate_insights(summary: dict, language: str = "English") -> str:
    """Optional written spending insights / budget tips from the forecast summary (FR11)."""
    prompt = (f"You are a friendly personal-finance coach for a Malaysian university student. Reply in {language}. "
              "Based on this JSON spending summary (amounts in MYR) give 3-5 short bullet points: key insight, "
              "categories likely to exceed budget next month, and one practical budget tip. "
              "No preamble.\n\n" + json.dumps(summary))
    return _call([{"text": prompt}], timeout=max(GEMINI_TIMEOUT, 20)).strip()
