"""Retraining the two Naive Bayes models with what users saved, checked before it is used (Admin Panel).

How the check works (so the numbers can be defended):
1. FIXED TEST SET. 20 % of the original training dataset is set aside with a fixed seed (42). It is the same
   rows every time, so 'before' and 'after' are measured on identical data and can be compared between runs.
   User examples whose text is in this test set are left out, so nothing leaks into the test.
2. BEFORE vs AFTER. Two models are trained the same way (TF-IDF + Multinomial NB, alpha = 1):
       before = the other 80 % of the dataset only (what IPECS ships with)
       after  = the same 80 % + the users' examples
   Both are scored with weighted F1 on the fixed test set.
3. USER EXAMPLES TEST. When there are at least 10 user examples, 20 % of them are also held out; 'before' and
   'after' are scored on those (accuracy). This shows whether IPECS learned what users corrected.
4. DECISION. The new model is used only if its F1 on the fixed test set is not lower than before by more than
   0.01 (TOLERANCE). Otherwise the current model is kept and nothing changes.
5. If accepted: the current model files are backed up (Undo puts them back), the final model is trained on the
   whole dataset + every user example, and the files are copied to Supabase Storage so the hosted version
   loads the same model.

Training examples contain only the text (shop or item name) and the category the user chose - no user,
amount or date (see admin_stats.training_examples)."""
import json
import shutil
from datetime import datetime

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.naive_bayes import MultinomialNB

from utils.config import (DATA_DIR, DATASET_PATH, ITEM_DATASET_PATH, ITEM_MODEL_PATH, ITEM_VECTORIZER_PATH,
                          MODEL_PATH, VECTORIZER_PATH)

SEED = 42
TOLERANCE = 0.01
MIN_USER_TEST = 10
BACKUP_DIR = DATA_DIR / "model_backup"
LOG_PATH = DATA_DIR / "retrain_log.json"
FILES = {"merchant": (MODEL_PATH, VECTORIZER_PATH), "item": (ITEM_MODEL_PATH, ITEM_VECTORIZER_PATH)}
LABELS = {"merchant": "Shop-name model", "item": "Item model"}


def _fit(texts, labels):
    vec = TfidfVectorizer(ngram_range=(1, 2), lowercase=True, sublinear_tf=True)
    clf = MultinomialNB(alpha=1.0).fit(vec.fit_transform(list(texts)), list(labels))
    return vec, clf


def _pred(model, texts):
    vec, clf = model
    return clf.predict(vec.transform(list(texts)))


def _split(kind):
    """The fixed split of the original dataset: (train_texts, train_labels, test_texts, test_labels)."""
    if kind == "merchant":
        df = pd.read_csv(DATASET_PATH).dropna(subset=["merchant", "category"])
        df["text"] = df["merchant"].astype(str).str.lower().str.strip()
        tr, te = train_test_split(df, test_size=0.2, random_state=SEED, stratify=df["category"])
    else:
        from training.train_item_model import _base_key
        df = pd.read_csv(ITEM_DATASET_PATH).dropna(subset=["item_name", "category"])
        df["text"] = df["item_name"].astype(str).str.lower().str.strip()
        df = df.drop_duplicates("text").reset_index(drop=True)
        a, b = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
                    .split(df, df["category"], df["text"].map(_base_key)))
        tr, te = df.iloc[a], df.iloc[b]
    return list(tr["text"]), list(tr["category"]), list(te["text"]), list(te["category"])


def evaluate(kind, examples) -> dict:
    """Before/after scores for one model. examples = [{'text', 'category'}] from users."""
    x_tr, y_tr, x_te, y_te = _split(kind)
    test_texts = set(x_te)
    clean = {}
    for e in examples:                                   # one label per text: the newest user choice wins
        txt = str(e.get("text") or "").lower().strip()
        if txt and e.get("category") and txt not in test_texts:
            clean[txt] = e["category"]
    ex = list(clean.items())
    if len(ex) >= MIN_USER_TEST:
        ex_tr, ex_te = train_test_split(ex, test_size=0.2, random_state=SEED)
    else:
        ex_tr, ex_te = ex, []
    before = _fit(x_tr, y_tr)
    after = _fit(x_tr + [t for t, _ in ex_tr], y_tr + [c for _, c in ex_tr])
    out = {"kind": kind, "examples": len(ex), "test_rows": len(x_te), "user_test_rows": len(ex_te),
           "f1_before": float(f1_score(y_te, _pred(before, x_te), average="weighted", zero_division=0)),
           "f1_after": float(f1_score(y_te, _pred(after, x_te), average="weighted", zero_division=0)),
           "user_before": None, "user_after": None}
    if ex_te:
        texts, labels = [t for t, _ in ex_te], [c for _, c in ex_te]
        out["user_before"] = float(accuracy_score(labels, _pred(before, texts)))
        out["user_after"] = float(accuracy_score(labels, _pred(after, texts)))
    out["accepted"] = len(ex) > 0 and out["f1_after"] >= out["f1_before"] - TOLERANCE
    if not ex:
        out["reason"] = "no_examples"
    elif not out["accepted"]:
        out["reason"] = "worse"
    return out


def _backup(kind) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    folder = BACKUP_DIR / f"{kind}_{stamp}"
    folder.mkdir(parents=True, exist_ok=True)
    for p in FILES[kind]:
        if p.exists():
            shutil.copy2(p, folder / p.name)
    return folder.name


def _reload(kind):
    if kind == "merchant":
        from src import classifier
        classifier._load()
    else:
        from src import item_classifier
        item_classifier._model = item_classifier._vec = None
        item_classifier._failed = False


def _log(entry):
    try:
        log = json.loads(LOG_PATH.read_text(encoding="utf-8"))
    except Exception:
        log = []
    log.insert(0, entry)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text(json.dumps(log[:20], indent=2), encoding="utf-8")


def history():
    try:
        return json.loads(LOG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []


def retrain() -> dict:
    """Evaluate both models; put each accepted one into use. Returns {'merchant': {...}, 'item': {...},
    'source': 'supabase'|'device', 'published': bool}."""
    from src import admin_stats
    merchants, items = admin_stats.training_examples()
    res = {"merchant": evaluate("merchant", merchants), "item": evaluate("item", items),
           "source": admin_stats.source(), "published": False, "at": datetime.now().isoformat(timespec="seconds")}
    changed = False
    for kind, examples in (("merchant", merchants), ("item", items)):
        r = res[kind]
        if not r["accepted"]:
            continue
        r["backup"] = _backup(kind)
        extra = [(e["text"], e["category"]) for e in examples if e.get("text") and e.get("category")]
        if kind == "merchant":
            from training import train_model
            train_model.train(verbose=False, extra=extra)
        else:
            from training import train_item_model
            train_item_model.train(verbose=False, extra=extra)
        _reload(kind)
        changed = True
    if changed:
        from src import model_store
        res["published"] = model_store.publish()
    _log(res)
    return res


def backups(kind):
    """Backup folder names of one model, newest first."""
    if not BACKUP_DIR.exists():
        return []
    return sorted((p.name for p in BACKUP_DIR.iterdir() if p.is_dir() and p.name.startswith(kind + "_")), reverse=True)


def undo(kind) -> bool:
    """Put back the model files from before the last accepted retraining (and share them again)."""
    names = backups(kind)
    if not names:
        return False
    folder = BACKUP_DIR / names[0]
    for p in FILES[kind]:
        src = folder / p.name
        if src.exists():
            shutil.copy2(src, p)
    shutil.rmtree(folder, ignore_errors=True)
    _reload(kind)
    from src import model_store
    model_store.publish()
    _log({"at": datetime.now().isoformat(timespec="seconds"), "undo": kind})
    return True
