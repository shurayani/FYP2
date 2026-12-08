"""Item-level categorisation (TF-IDF + Multinomial Naive Bayes trained on training/receipt_items_dataset.csv).

The model is optional: if the CSV / model files are missing every function simply does nothing."""
import re

import joblib

from utils.config import ITEM_DATASET_PATH, ITEM_MIN_CONF, ITEM_MODEL_PATH, ITEM_VECTORIZER_PATH

_model = None
_vec = None
_failed = False


def _ensure() -> bool:
    global _model, _vec, _failed
    if _model is not None:
        return True
    if _failed:
        return False
    try:
        try:
            _model = joblib.load(ITEM_MODEL_PATH)
            _vec = joblib.load(ITEM_VECTORIZER_PATH)
        except Exception:                                   # missing / incompatible files -> (re)train
            if not ITEM_DATASET_PATH.exists():
                raise FileNotFoundError(str(ITEM_DATASET_PATH))
            from training.train_item_model import train
            train(verbose=False)
            _model = joblib.load(ITEM_MODEL_PATH)
            _vec = joblib.load(ITEM_VECTORIZER_PATH)
        return True
    except Exception:
        _failed = True
        _model = _vec = None
        return False


def available() -> bool:
    return _ensure()


def predict(name: str, allowed=None):
    """Return (category, confidence). `allowed` = category names the user has; the model is then restricted to those."""
    if not _ensure() or not (name or "").strip():
        return None, 0.0
    proba = _model.predict_proba(_vec.transform([name.lower().strip()]))[0]
    classes = list(_model.classes_)
    idx = [i for i, c in enumerate(classes) if allowed is None or c in allowed]
    if not idx:
        return None, 0.0
    best = max(idx, key=lambda i: proba[i])
    return str(classes[best]), float(proba[best])             # absolute probability: no inflation when classes are excluded


def classify_items(items, allowed=None):
    """Add the model's opinion to every item (dicts with name / amount / category).
    * category missing                         -> filled by the model when it is confident   (model_filled = True)
    * Gemini's category differs and the model is confident -> the MODEL's category is used, Gemini's is kept in
      gemini_category and shown as a note (model_chosen = True). Reason: the model is trained on the IPECS
      category definitions (e.g. packaged snacks = Groceries), while Gemini uses its own; on 191 real receipt
      items this rule gave 79.6% correct categories, against 74.3% for Gemini alone and 77.5% for the model alone.
    * model not confident -> Gemini's category stays (Gemini knows unfamiliar products such as an earphone).
    Names that are only a code/number are never classified. The user's own earlier choice (src/personal.py) is
    applied after this and always wins."""
    if not items or not _ensure():
        return items
    for it in items:
        if not re.search(r"[A-Za-z]{3,}", it.get("name") or ""):
            continue
        cat, conf = predict(it["name"], allowed)
        if cat is None or conf < ITEM_MIN_CONF:
            continue
        it["model_category"], it["model_conf"] = cat, round(conf, 3)
        if not it.get("category"):
            it["category"] = cat
            it["model_filled"] = True
        elif it["category"] != cat:
            it["gemini_category"] = it["category"]
            it["category"] = cat
            it["model_chosen"] = True
    return items
