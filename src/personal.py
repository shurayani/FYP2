"""Personal memory - the part of IPECS that LEARNS from each user.

Every time a user saves a transaction or a receipt item, the category they chose is kept in their own data.
The next time the same shop or the same item appears, IPECS uses the user's own earlier choice instead of the
general model. Example: the model thinks "MR DIY" is Shopping; the user changes it to Education twice (they buy
stationery there) -> the next MR DIY receipt is put in Education automatically.

No extra table is needed: the memory is read from TRANSACTIONS and TRANSACTION_ITEMS, so it is synchronised to
the user's other devices like any other record. The admin can also retrain the general models with these
corrections (retrain_models below), so every user benefits."""
import re

from src import db_manager as db


def norm(text: str) -> str:
    """'MILO 1KG ' -> 'milo 1kg' (lower case, single spaces, letters and digits only)."""
    return " ".join(re.findall(r"[a-z0-9]+", (text or "").lower()))


def merchant_memory(user_id, merchant):
    """{"id", "name", "times"} of the category the user chose most often for this shop, or None if the shop is new.
    On a tie the most recent choice wins."""
    if not norm(merchant):
        return None
    rows = db.merchant_category_history(user_id, merchant)     # newest first
    similar = False
    if not rows:                                               # no exact match: a shop with a similar name
        rows, similar = similar_merchants(user_id, merchant), True
    if not rows:
        return None
    counts, first_seen, names = {}, {}, {}
    for pos, r in enumerate(rows):
        cid = r["category_id"]
        counts[cid] = counts.get(cid, 0) + 1
        first_seen.setdefault(cid, pos)
        names[cid] = r["category_name"]
    best = max(counts, key=lambda c: (counts[c], -first_seen[c]))
    return {"id": best, "name": names[best], "times": counts[best], "similar": similar}


# words that say nothing about what was bought
_GENERIC = {"sdn", "bhd", "berhad", "enterprise", "ent", "trading", "the", "and", "dan", "kedai", "restoran", "restaurant",
            "cafe", "store", "shop", "mart", "co", "plt", "resources", "services", "global", "malaysia", "m"}


def _words(text):
    return {w for w in norm(text).split() if len(w) >= 3 and w not in _GENERIC and not w.isdigit()}


def similar_merchants(user_id, merchant):
    """Earlier transactions whose shop name contains all the words of this one, or the other way round.
    Example: "sewa" matches "sewa rumah" (both are rent), "kfc" matches "kfc kota kinabalu"."""
    words = _words(merchant)
    if not words:
        return []
    out = []
    for r in db.merchant_rows(user_id):
        other = _words(r["merchant"])
        if other and (words <= other or other <= words):
            out.append(r)
    return out[:20]


def apply_item_memory(user_id, items, allowed=None):
    """Give each item the category the user chose for the same item name before (marked remembered = True)."""
    if not items:
        return items
    memory = {}
    for r in db.item_category_history(user_id):     # newest first -> keep the first (latest) choice
        memory.setdefault(norm(r["item_name"]), r["category_name"])
    for it in items:
        cat = memory.get(norm(it.get("name")))
        if cat and (allowed is None or cat in allowed):
            if it.get("category") and it["category"] != cat:
                it["model_category"] = it["category"]  # what Gemini / the model said, shown as a note
            it["category"], it["remembered"] = cat, True
            it.pop("model_filled", None)
            it.pop("model_chosen", None)
    return items


def retrain_models():
    """Admin action: add the users' saved choices to the training data and retrain both Naive Bayes models.
    Returns {"merchant_examples", "item_examples", "merchant_f1", "item_f1"}."""
    merchants, items = db.correction_examples()
    from training import train_item_model, train_model
    m_f1 = train_model.train(verbose=False, extra=[(r["text"], r["category"]) for r in merchants])
    i_f1 = train_item_model.train(verbose=False, extra=[(r["text"], r["category"]) for r in items])
    from src import classifier, item_classifier
    classifier._load()                              # use the new models straight away
    item_classifier._model = item_classifier._vec = None
    item_classifier._failed = False
    return {"merchant_examples": len(merchants), "item_examples": len(items),
            "merchant_f1": m_f1, "item_f1": i_f1}
